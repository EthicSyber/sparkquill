/**
 * Polynomials, factoring, simplifying and solving, with the steps written out.
 * Mirrors src/sparkquill/mathkit/algebra.py. A polynomial is a list of
 * fractions, lowest power first. A step is [what was done, tree or null].
 */
import { MathDomainError, MathLimitError, MathSyntaxError, MathUnsolvedError } from '../errors.js';
import { Q, absBig, gcdBig, sortBy } from './rational.js';
// prettier-ignore
import { E, HALF, I, INF, MINUS, ONE, PI, ZERO, Expr, add, cdiv, compileReal, content, decimal, div, evalf, expand, fn, has, isInt, isNum, isZero,
  letters, mul, neg, num, partsOf, power, rebuild, sameValue, splitCoef, sub, subs, sym, treeOf, walk, writtenTerms } from './expr.js';
import { toText } from './syntax.js';
import * as trig from './trig.js';

const MAX_DEGREE = 12;
const MAX_COEF = new Q(10n ** 12n);
const MAX_TERMS = 24; // more than this is no help as a step
const Q0 = new Q(0);
const Q1 = new Q(1);

/** Whether an error is one of these classes; anything else is a bug and goes on. */
export function onlyThese(err, ...classes) {
  if (!classes.some((c) => err instanceof c)) throw err;
}

const termsOf = (e) => (e.kind === '+' ? e.args : [e]);
const factorsOf = (e) => (e.kind === '*' ? e.args : [e]);

// --- polynomials ------------------------------------------------------------

const isNil = (c) => (c instanceof Q ? !c.sign : c.key === '0');

export function trim(p) {
  let n = p.length;
  while (n > 1 && isNil(p[n - 1])) n -= 1;
  return p.slice(0, n);
}

const isNilPoly = (p) => p.length === 1 && isNil(p[0]);

/** `[c0, c1, ...]` with `e = c0 + c1*x + ...`, or null when `e` is not a polynomial in `x`. */
export function coefficients(e, x) {
  const out = [];
  for (const t of termsOf(expand(e))) {
    let n = 0n;
    const rest = [];
    for (const f of factorsOf(t)) {
      if (f.key === x) n += 1n;
      else if (f.kind === '^' && f.args[0].key === x && isInt(f.args[1]) && f.args[1].q.sign > 0) n += f.args[1].q.n;
      else if (has(f, x)) return null;
      else rest.push(f);
    }
    if (n > 200n) throw new MathLimitError('That power is too large.');
    (out[Number(n)] ||= []).push(mul(...rest));
  }
  return trim(Array.from(out, (list) => add(...(list || [ZERO]))));
}

/** The coefficients as fractions, or null. */
export function polyOf(e, x) {
  const cs = coefficients(e, x);
  return cs && cs.every(isNum) ? cs.map((c) => c.q) : null;
}

export function polyExpr(p, x) {
  const s = sym(x);
  return add(...p.map((c, k) => (k ? mul(num(c), power(s, num(k))) : num(c))));
}

export function polyMul(a, b) {
  const out = Array.from({ length: a.length + b.length - 1 }, () => Q0);
  a.forEach((x, i) =>
    b.forEach((y, j) => {
      out[i + j] = out[i + j].add(x.mul(y));
    }),
  );
  return trim(out);
}

/** Quotient and remainder. */
export function polyDiv(a, b) {
  if (isNilPoly(b)) throw new MathDomainError("You can't divide by zero.");
  let rest = [...a];
  const out = Array.from({ length: Math.max(1, a.length - b.length + 1) }, () => Q0);
  while (rest.length >= b.length && !isNilPoly(rest)) {
    const k = rest.length - b.length;
    const c = rest.at(-1).div(b.at(-1));
    out[k] = c;
    b.forEach((y, i) => {
      rest[i + k] = rest[i + k].sub(c.mul(y));
    });
    rest = trim(rest.length > 1 ? rest.slice(0, -1) : [Q0]);
  }
  return [trim(out), rest];
}

export function polyGcd(a, b) {
  while (!isNilPoly(b)) [a, b] = [b, polyDiv(a, b)[1]];
  return isNilPoly(a) ? a : a.map((c) => c.div(a.at(-1)));
}

export function polyDiff(p) {
  const out = p.map((c, k) => c.mul(new Q(k))).slice(1);
  return out.length ? out : [Q0];
}

/** The content, with the sign of the first term, and the polynomial with whole coefficients that is left. */
export function primitive(p) {
  let top = 0n;
  let below = 1n;
  for (const c of p) {
    top = gcdBig(top, c.n);
    below = (below * c.d) / gcdBig(below, c.d);
  }
  if (!top) return [Q1, p];
  const c = new Q(p.at(-1).sign < 0 ? -top : top, below);
  return [c, p.map((x) => x.div(c))];
}

const csub = (a, b) => [a[0] - b[0], a[1] - b[1]];
const cmul = (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]];
const roundTo8 = (x) => Math.round(x * 1e8) / 1e8;

/** Every root as [real, imaginary], for a polynomial without repeated roots (Durand and Kerner's method). */
export function polyRoots(p) {
  const n = p.length - 1;
  if (n < 1) return [];
  const cs = p.map((c) => c.div(p.at(-1)).toNumber());
  const low = cs.slice(0, -1);
  const size = Math.min(1 + Math.max(...low.map(Math.abs)), 2 * Math.max(...low.map((c, k) => Math.abs(c) ** (1 / (n - k))))) || 1;
  const roots = [];
  let z = [size * 0.4, size * 0.9];
  const turn = [Math.cos(2.4), Math.sin(2.4)];
  for (let k = 0; k < n; k += 1) {
    const s = 1 - (0.3 * k) / n;
    roots.push([z[0] * s, z[1] * s]);
    z = cmul(z, turn);
  }
  const at = (v) => cs.reduceRight((out, c) => [out[0] * v[0] - out[1] * v[1] + c, out[0] * v[1] + out[1] * v[0]], [0, 0]);
  for (let round = 0; round < 800; round += 1) {
    let moved = 0;
    for (let i = 0; i < n; i += 1) {
      let d = [1, 0];
      for (let j = 0; j < n; j += 1) if (j !== i) d = cmul(d, csub(roots[i], roots[j]));
      if (d[0] === 0 && d[1] === 0) d = [1e-12, 0];
      const step = cdiv(at(roots[i]), d);
      roots[i] = csub(roots[i], step);
      moved = Math.max(moved, Math.hypot(...step) / (1e-9 + Math.hypot(...roots[i])));
    }
    if (moved < 1e-15) break;
  }
  const tidy = roots.map((r) => [r[0], Math.abs(r[1]) < 1e-9 * (1 + Math.hypot(...r)) ? 0 : r[1]]);
  return sortBy(tidy, (r) => r.map(roundTo8));
}

function* choose(n, d) {
  const pick = Array.from({ length: d }, (_, i) => i);
  for (;;) {
    yield [...pick];
    let i = d - 1;
    while (i >= 0 && pick[i] === n - d + i) i -= 1;
    if (i < 0) return;
    pick[i] += 1;
    for (let j = i + 1; j < d; j += 1) pick[j] = pick[j - 1] + 1;
  }
}

/** A factor with whole coefficients that divides `p` evenly, built from groups of its roots, or null. */
function findFactor(p) {
  const n = p.length - 1;
  const roots = polyRoots(p);
  for (let d = 1; d <= Math.floor(n / 2); d += 1) {
    for (const pick of choose(n, d)) {
      let cand = [[p.at(-1).toNumber(), 0]];
      for (const i of pick) {
        const next = Array.from({ length: cand.length + 1 }, () => [0, 0]);
        cand.forEach((c, k) => {
          next[k + 1] = [next[k + 1][0] + c[0], next[k + 1][1] + c[1]];
          next[k] = csub(next[k], cmul(c, roots[i]));
        });
        cand = next;
      }
      if (cand.some((c) => Math.abs(c[1]) > 0.01 || Math.abs(c[0] - Math.floor(c[0] + 0.5)) > 0.01)) continue;
      const whole = primitive(cand.map((c) => new Q(BigInt(Math.floor(c[0] + 0.5)))))[1];
      if (whole.length - 1 === d && isNilPoly(polyDiv(p, whole)[1])) return whole;
    }
  }
  return null;
}

/** The irreducible factors of a whole, primitive polynomial without repeated ones. */
function split(p) {
  const out = [];
  while (p.length - 1 > 1) {
    if (p.length - 1 > MAX_DEGREE || p.some((c) => c.abs().cmp(MAX_COEF) > 0)) throw new MathLimitError('That polynomial is too large to factor.');
    const found = findFactor(p);
    if (!found) break;
    out.push(found);
    [, p] = primitive(polyDiv(p, found)[0]);
  }
  if (p.length > 1) out.push(p);
  return out;
}

/** The number in front, and each irreducible factor with how often it comes. */
export function factorPoly(poly) {
  let [c, p] = primitive(poly);
  if (p.length === 1) return [c.mul(p[0]), []];
  const out = [];
  let k = 0;
  while (!p[0].sign) {
    p = p.slice(1);
    k += 1;
  }
  if (k) out.push([[Q0, Q1], k]);
  if (p.length > 1) {
    let g = polyGcd(p, polyDiff(p));
    let [flat] = polyDiv(p, g);
    for (let n = 1; flat.length > 1; n += 1) {
      // Yun: pull the factors out by how often they come
      const shared = polyGcd(flat, g);
      const [alone] = polyDiv(flat, shared);
      if (alone.length > 1) out.push(...split(primitive(alone)[1]).map((f) => [f, n]));
      flat = shared;
      [g] = polyDiv(g, shared);
    }
  }
  return [c, sortBy(out, (f) => [f[0].length, [...f[0]].reverse().map((x) => x.abs()), f[0]])];
}

/** `e` as one numerator over one denominator. */
export function asFraction(e) {
  if (e.kind === 'n') return [num(e.q.n), num(e.q.d)];
  if (e.kind === '^' && splitCoef(e.args[1])[0].sign < 0) {
    const [top, low] = asFraction(power(e.args[0], neg(e.args[1])));
    return [low, top];
  }
  if (e.kind === '^' && isInt(e.args[1])) return asFraction(e.args[0]).map((v) => power(v, e.args[1]));
  if (e.kind === '*') {
    const pairs = e.args.map(asFraction);
    return [mul(...pairs.map((p) => p[0])), mul(...pairs.map((p) => p[1]))];
  }
  if (e.kind === '+') {
    let [top, low] = [ZERO, ONE];
    for (const t of e.args) {
      const [a, b] = asFraction(t);
      if (a.key === '0') continue;
      if (b.key === low.key) {
        top = add(top, a);
        continue;
      }
      const extra = div(b, low); // what b has that low lacks, when it is that simple
      const [up, under] = extra.kind === '+' ? [b, low] : asFraction(extra);
      top = add(mul(top, up), mul(a, under));
      low = mul(low, up);
    }
    return [top, low];
  }
  return [e, ONE];
}

/** One fraction, with what the top and bottom share divided out. */
export function together(e) {
  const [top, low] = asFraction(e).map(expand);
  const names = [...new Set([...letters(top), ...letters(low)])];
  if (names.length === 1 && low.kind !== 'n') {
    const [x] = names;
    let [a, b] = [polyOf(top, x), polyOf(low, x)];
    if (a && b && !isNilPoly(b)) {
      const g = polyGcd(a, b);
      if (g.length > 1) [a, b] = [polyDiv(a, g)[0], polyDiv(b, g)[0]];
      const [ca, pa] = primitive(a);
      const [cb, pb] = primitive(b);
      const c = ca.div(cb);
      return div(mul(num(c.n), polyExpr(pa, x)), mul(num(c.d), polyExpr(pb, x)));
    }
  }
  if (names.length > 1 && top.kind === '+' && low.kind === '+' && top.args.length + low.args.length <= MAX_TERMS && isPoly(top) && isPoly(low)) {
    const [a, b] = [pieces(factor(top)), pieces(factor(low))];
    const shared = share([a[1], b[1]]);
    if (shared.size) return div(expand(without(...a, shared)), expand(without(...b, shared)));
  }
  return div(top, low);
}

/** `e` as a product of factors that can't be split further, with whole numbers. */
export function factor(e) {
  const names = letters(e);
  const [, low] = asFraction(e);
  if (low.kind !== 'n' && letters(low).length) {
    const [a, b] = asFraction(together(e));
    return div(factor(a), factor(b));
  }
  if (names.length === 1) {
    const p = polyOf(e, names[0]);
    if (p) {
      const [c, fs] = factorPoly(p);
      return mul(num(c), ...fs.map(([f, k]) => power(polyExpr(f, names[0]), num(k))));
    }
  }
  return factorMany(expand(e));
}

const isPoly = (e) => [...walk(e)].every((k) => 'ns+*^'.includes(k.kind));

/** Several letters: the common factor, then what whole groups share, then a form in one or two of the letters. */
function factorMany(e, steps = []) {
  if (e.kind !== '+') return e;
  const shared = [];
  for (const name of letters(e)) {
    let low = null;
    for (const t of e.args) {
      let k = new Q(0);
      for (const f of factorsOf(t)) {
        if (f.key === name) k = Q1;
        else if (f.kind === '^' && f.args[0].key === name && isInt(f.args[1])) k = f.args[1].q;
      }
      low = low === null || k.cmp(low) < 0 ? k : low;
    }
    if (low.sign) shared.push(power(sym(name), num(low)));
  }
  // e^x or sin(x) in every term
  const more = share(e.args.map((t) => new Map([...pieces(t)[1]].filter(([, [f]]) => f.kind === 'f' || f.kind === '^'))));
  const out = mul(num(content(e)), ...shared, productOf(more));
  const rest = expand(div(e, out));
  if (out.key !== '1') steps.push([`Take out ${by(out)}, which is in every term.`, treeOf(mul(out, rest))]);
  if (rest.kind !== '+' || !isPoly(rest) || rest.args.length > MAX_TERMS) return mul(out, rest);
  const names = letters(rest);
  if (names.length === 1 && polyOf(rest, names[0])) {
    const whole = mul(out, factor(rest));
    if (whole.key !== mul(out, rest).key) steps.push(['Factor what is left.', treeOf(whole)]);
    return whole;
  }
  for (const name of names) {
    const found = groups(rest, name);
    if (!found) continue;
    const [g, left, raw] = found;
    steps.push([`Group the terms by ${name}, and factor each group.`, out.key === '1' ? raw : ['mul', treeOf(out), raw]]);
    steps.push([`Every group has ${by(g)}, so take it out.`, treeOf(mul(out, g, left))]);
    const [a, b] = [factor(g), factor(left)];
    const whole = mul(out, a, b);
    if (a.key !== g.key || b.key !== left.key) steps.push(['Factor what is left.', treeOf(whole)]);
    return whole;
  }
  const found = inTwoLetters(rest, names) || likeQuadratic(rest, names);
  if (!found) return mul(out, rest);
  const whole = mul(out, found);
  const ts = writtenTerms(rest);
  const [a, b] = ts.length === 2 ? [exactRoot(ts[0]), exactRoot(neg(ts[1]))] : [];
  let say = `Factor it like a polynomial in ${names[0]}, with the other letters as numbers.`;
  if (a && b) say = `This is a difference of squares, of ${by(a)} and ${by(b)}.`;
  else if (ts.length === 3 && found.kind === '^') say = 'This is a square: two squares, and twice their product in the middle.';
  steps.push([say, treeOf(whole)]);
  return whole;
}

function likeQuadratic(e, names) {
  for (const name of names) {
    const cs = coefficients(e, name);
    if (!cs || cs.length !== 3) continue;
    const d = exactRoot(expand(sub(mul(cs[1], cs[1]), mul(num(4), cs[2], cs[0]))));
    if (!d || !isNum(cs[2])) continue;
    const lead = mul(num(2), cs[2], sym(name));
    const [l1, l2] = [expand(add(lead, cs[1], neg(d))), expand(add(lead, cs[1], d))];
    const [k1, k2] = [content(l1), content(l2)];
    const k = k1.mul(k2).div(cs[2].q.mul(new Q(4)));
    return mul(num(k), expand(mul(num(Q1.div(k1)), l1)), expand(mul(num(Q1.div(k2)), l2)));
  }
  return null;
}

/** A factored product as its number and a Map of its other factors with their exponents. `y - x` counts as `-(x - y)`. */
function pieces(e) {
  let front = ONE;
  const out = new Map();
  for (const f of factorsOf(e)) {
    const isPower = f.kind === '^' && isInt(f.args[1]) && f.args[1].q.sign > 0;
    let base = isPower ? f.args[0] : f;
    const n = isPower ? Number(f.args[1].q.n) : 1;
    if (base.kind === 'n') {
      front = mul(front, f);
      continue;
    }
    if (base.kind === '+' && splitCoef(writtenTerms(base)[0])[0].sign < 0) {
      base = expand(neg(base));
      if (n % 2) front = neg(front);
    }
    out.set(base.key, [base, (out.get(base.key)?.[1] || 0) + n]);
  }
  return [front, out];
}

/** The factors that all of them have. */
function share([first, ...others]) {
  const both = [...first].filter(([k]) => others.every((p) => p.has(k)));
  return new Map(both.map(([k, [f, n]]) => [k, [f, Math.min(n, ...others.map((p) => p.get(k)[1]))]]));
}

const productOf = (part) => mul(...[...part.values()].map(([f, n]) => power(f, num(n))));
const without = (front, part, shared) => mul(front, ...[...part].map(([k, [f, n]]) => power(f, num(n - (shared.get(k)?.[1] || 0)))));

/** What every coefficient of `name` shares, what is left without it, and the sorted sum. Null when they share nothing. */
function groups(e, name) {
  const cs = coefficients(e, name);
  if (!cs || cs.length < 2) return null;
  const at = (k) => power(sym(name), num(k));
  const factored = cs
    .map((c, k) => [k, c])
    .filter(([, c]) => c.key !== '0')
    .reverse()
    .map(([k, c]) => [k, factor(c)]);
  const parts = factored.map(([, f]) => pieces(f));
  const shared = share(parts.map((p) => p[1]));
  if (!shared.size) return null;
  const left = expand(add(...factored.map(([k], i) => mul(without(...parts[i], shared), at(k)))));
  return [productOf(shared), left, ['add', ...factored.map(([k, f]) => treeOf(mul(at(k), f)))]];
}

const inTwo = (p, x, y, degree) => add(...p.map((c, k) => mul(num(c), power(sym(x), num(k)), power(sym(y), num(degree - k)))));

/** `x^3 - y^3`: two letters, and the same degree in every term. It's a polynomial in one letter in disguise. */
function inTwoLetters(e, names) {
  if (names.length !== 2) return null;
  const [x, y] = names;
  const degrees = new Set();
  for (const t of e.args) {
    const fs = factorsOf(t);
    if (fs.every((f) => f.kind !== '^' || isInt(f.args[1]))) {
      degrees.add(fs.reduce((n, f) => n + (f.kind === '^' ? Number(f.args[1].q.n) : Number(f.kind === 's')), 0));
    }
  }
  const p = polyOf(subs(e, { [y]: ONE }), x);
  if (degrees.size !== 1 || !p || expand(sub(inTwo(p, x, y, [...degrees][0]), e)).key !== '0') return null;
  const [c, fs] = factorPoly(p);
  if (fs.length === 1 && fs[0][1] === 1) return null;
  return mul(num(c), ...fs.map(([f, k]) => power(inTwo(f, x, y, f.length - 1), num(k))));
}

/** How `e` is factored. Empty when it is factored already, or can't be. */
export function factorSteps(e) {
  const names = letters(e);
  const done = factor(e);
  if (done.key === e.key || !names.length || letters(asFraction(e)[1]).length) return [];
  const flat = expand(e);
  let steps = [];
  if (names.length === 1) {
    const p = polyOf(e, names[0]);
    if (p) steps = polyFactorSteps(p, names[0]);
  } else factorMany(flat, steps);
  if (steps.length && flat.key !== e.key && flat.key !== done.key) steps.unshift(['Multiply out and collect like terms.', treeOf(flat)]);
  return steps;
}

/** The school way to factor a polynomial in one letter. */
export function polyFactorSteps(p, x) {
  if (p.length > 1 + MAX_DEGREE || !factorPoly(p)[1].length) return [];
  const k = p.findIndex((c) => c.sign);
  const [c, rest] = primitive(p.slice(k));
  if (rest.length < 2) return [];
  const front = mul(num(c), power(sym(x), num(k)));
  const steps = [];
  const done = [];
  let todo = [rest];
  const put = (say, raw = null) => {
    const t = mul(front, ...[...done, ...todo].map((f) => polyExpr(f, x)));
    if (raw) steps.push([say, t.key === '1' ? raw : ['mul', treeOf(t), raw]]);
    else steps.push([say, treeOf(t)]);
  };
  if (front.key === '-1') put('Take out -1, so that the first term is positive.');
  else if (front.kind === 'n' && !c.isInt) put(`Take out ${by(front)}, so that only whole numbers are left.`);
  else if (front.key !== '1') put(`Take out ${by(front)}, which is in every term.`);
  while (todo.length) {
    const [q] = todo;
    todo = todo.slice(1);
    const found = splitOnce(q, x);
    if (!found) {
      done.push(q);
      continue;
    }
    const [lines, now] = found;
    lines.slice(0, -1).forEach(([say, raw]) => put(say, raw));
    todo = [...now, ...todo];
    put(lines.at(-1)[0]);
  }
  return steps;
}

/** The whole number whose nth power is `q`, or null. */
function exactly(q, n) {
  const r = power(num(q.abs()), num(1, n));
  if (!isInt(r) || (q.sign < 0 && n % 2 === 0)) return null;
  return q.sign < 0 ? r.q.neg() : r.q;
}

/** One step of factoring: the lines to say, the last one without a tree, and the pieces. */
function splitOnce(q, x) {
  const [, fs] = factorPoly(q);
  if (fs.length === 1 && fs[0][1] === 1) return null;
  const n = q.length - 1;
  const [a, c] = [q[n], q[0]];
  const at = (h, top, low) => [low, ...Array(h - 1).fill(Q0), top];
  const show = (p) => by(polyExpr(p, x));
  /** `one*x^h*(g) + two*(g)` */
  const grouped = (h, g, one, two) => {
    const inner = treeOf(polyExpr(g, x));
    const last = ['mul', ['num', String(two.abs())], inner];
    return ['add', ['mul', treeOf(polyExpr(at(h, one, Q0), x)), inner], two.sign < 0 ? ['neg', last] : last];
  };
  const h = n % 2 === 0 && q.every((v, i) => !v.sign || i === 0 || i === n / 2 || i === n) ? n / 2 : 0;
  const b = q[h];
  const root = h ? exactly(b.mul(b).sub(a.mul(c).mul(new Q(4))), 2) : null;
  if (root && !b.sign) {
    const [one, two] = [exactly(a, 2), exactly(c.neg(), 2)];
    return [[[`This is a difference of squares, of ${show(at(h, one, Q0))} and ${two}.`]], [at(h, one, two), at(h, one, two.neg())]];
  }
  if (root && !root.sign) {
    const [one, two] = [exactly(a, 2), exactly(c, 2)];
    const f = at(h, one, b.sign > 0 ? two : two.neg());
    return [[[`This is a square: ${show(at(h, one, Q0))} and ${two} are squared, and the middle is twice their product.`]], [f, f]];
  }
  if (root) {
    let [r, s] = [b.add(root).div(new Q(2)), b.sub(root).div(new Q(2))];
    if (r.abs().cmp(s.abs()) < 0) [r, s] = [s, r];
    const read = h > 1 ? `Read it as a quadratic in ${show(at(h, Q1, Q0))}. ` : '';
    if (a.is(1)) return [[[`${read}Two numbers with the product ${c} and the sum ${b}: ${r} and ${s}.`]], [at(h, Q1, r), at(h, Q1, s)]];
    const [k1, g] = primitive(at(h, a, r));
    const k2 = s.div(g.at(-1));
    const middle = [
      [n, a],
      [h, r],
      [h, s],
    ].map(([k, v]) => treeOf(polyExpr(at(k, v, Q0), x)));
    return [
      [
        [
          `${read}Two numbers with the product ${a}*(${c}) = ${a.mul(c)} and the sum ${b}: ${r} and ${s}. Split the middle term with them.`,
          ['add', ...middle, treeOf(num(c))],
        ],
        ['Take out what each pair shares.', grouped(h, g, k1, k2)],
        [`Both parts have ${show(g)}, so take it out.`],
      ],
      [g, at(h, k1, k2)],
    ];
  }
  if (n % 3 === 0 && !q.slice(1, -1).some((v) => v.sign)) {
    const [one, two] = [exactly(a, 3), exactly(c, 3)];
    if (one && two) {
      const m = n / 3;
      const gap = Array(m - 1).fill(Q0);
      const say = `This is a ${two.sign > 0 ? 'sum' : 'difference'} of cubes, of ${show(at(m, one, Q0))} and ${two.abs()}.`;
      return [[[say]], [at(m, one, two), [two.mul(two), ...gap, one.mul(two).neg(), ...gap, one.mul(one)]]];
    }
  }
  if (n === 3 && q.every((v) => v.sign) && q[3].mul(q[0]).cmp(q[2].mul(q[1])) === 0) {
    const [k1, g] = primitive([q[2], q[3]]);
    const k2 = q[1].div(g[1]);
    return [
      [['Group the terms in pairs, and take out what each pair shares.', grouped(2, g, k1, k2)], [`Both parts have ${show(g)}, so take it out.`]],
      [g, [k2, Q0, k1]],
    ];
  }
  const lines = fs.map(([f]) => f).filter((f) => f.length === 2);
  if (lines.length) {
    const [f] = sortBy(lines, (l) => [l[1], l[0].abs(), l[0]]);
    return [[[`${x} = ${f[0].div(f[1]).neg()} makes it 0, so ${show(f)} is a factor. Divide by it.`]], [f, polyDiv(q, f)[0]]];
  }
  return [[['No whole number and no fraction makes it 0, but it still splits.']], fs.flatMap(([f, k]) => Array(k).fill(f))];
}

/** How a fraction of polynomials gets shorter, and which values are left out because of it: [steps, note]. */
export function cancelSteps(e) {
  if (e.kind !== '*' && e.kind !== '^') return [[], ''];
  const [top, low] = asFraction(e);
  const names = [...new Set([...letters(top), ...letters(low)])];
  if (!letters(low).length || !isPoly(top) || !isPoly(low)) return [[], ''];
  const [a, b] = [factor(top), factor(low)];
  const shared = share([pieces(a)[1], pieces(b)[1]]);
  if (!shared.size) return [[], ''];
  const steps = [];
  if (a.key !== top.key || b.key !== low.key) steps.push(['Factor above and below the line.', ['div', treeOf(a), treeOf(b)]]);
  steps.push([`Divide above and below by ${by(productOf(shared))}.`, treeOf(together(e))]);
  if (names.length > 1) return [steps, ''];
  const lines = [...shared.values()].map(([f]) => polyOf(f, names[0])).filter((p) => p?.length === 2);
  const zeros = sortBy(
    lines.map((p) => p[0].div(p[1]).neg()),
    (z) => z,
  );
  return [steps, zeros.length ? `Only where the first fraction has a value: ${names[0]} can't be ${zeros.join(' or ')}.` : ''];
}

/** `s` with `s^2 = e`, when it is a polynomial. */
function exactRoot(e) {
  if (e.key === '0') return ZERO;
  if (e.kind !== '+') {
    const parts = factorsOf(power(e, HALF)).map((f) => (f.kind === 'f' && f.name === 'abs' ? f.args[0] : f));
    return parts.some((f) => f.kind === 'f' || (f.kind === '^' && !isInt(f.args[1])) || f.key === '#i') ? null : mul(...parts);
  }
  const [name] = letters(e);
  const cs = name ? coefficients(e, name) : null;
  if (cs && cs.length === 3) {
    const [a, c] = [exactRoot(cs[2]), exactRoot(cs[0])];
    if (a && c) {
      for (const sign of [c, neg(c)]) {
        const s = add(mul(a, sym(name)), sign);
        if (expand(sub(mul(s, s), e)).key === '0') return s;
      }
    }
  }
  return null;
}

// --- simplify ---------------------------------------------------------------

export const size = (e) => toText(treeOf(e)).length;

export function mapParts(e, change) {
  return change(
    e.kind === 'n' || e.kind === 's' || e.kind === 'c'
      ? e
      : rebuild(
          e,
          e.args.map((a) => mapParts(a, change)),
        ),
  );
}

/** sin^2 as 1 - cos^2, or the other way around. */
export const squares = (e, one, other) =>
  expand(
    mapParts(expand(e), (x) => {
      const [f, n] = x.kind === '^' ? x.args : [];
      if (!f || f.kind !== 'f' || f.name !== one || !isInt(n) || n.q.n < 2n) return x;
      return mul(power(f, num(n.q.n % 2n)), power(sub(ONE, power(fn(other, f.args[0]), num(2))), num(n.q.n / 2n)));
    }),
  );

function quotient(x) {
  if (x.kind !== '*') return x;
  for (const f of x.args) {
    if (f.kind !== 'f' || f.name !== 'sin') continue;
    const cos = power(fn('cos', f.args[0]), MINUS);
    if (x.args.some((g) => g.key === cos.key)) return mul(...x.args.filter((g) => g.key !== f.key && g.key !== cos.key), fn('tan', f.args[0]));
  }
  return x;
}

/** `1/(1 + sqrt(2))` without the root below the line. */
function clearRoot(e) {
  const [top, raw] = asFraction(e);
  const low = expand(raw);
  if (low.kind === '+' && low.args.length === 2) {
    const other = add(low.args[0], neg(low.args[1]));
    const flat = expand(mul(low, other));
    if (flat.kind === 'n' && flat.key !== '0') return expand(div(expand(mul(top, other)), flat));
  }
  return e;
}

/** The number in front, the base and what is inside, for a term such as `3 log(x, 2)`, or null. */
export function logParts(t) {
  const [c, f] = splitCoef(t);
  if (f.kind !== 'f' || (f.name !== 'ln' && f.name !== 'log')) return null;
  return [c, f.name === 'ln' ? E : f.args[1], f.args[0]];
}

function joinTheLogs(x) {
  if (x.kind !== '+') return x;
  const groups = new Map();
  const rest = [];
  for (const t of x.args) {
    const p = logParts(t);
    if (p) groups.set(p[1].key, [...(groups.get(p[1].key) || []), [t, p]]);
    else rest.push(t);
  }
  for (const g of groups.values()) {
    rest.push(g.length > 1 ? fn('log', mul(...g.map(([, [c, , a]]) => power(a, num(c)))), g[0][1][1]) : g[0][0]);
  }
  return add(...rest);
}

/** `ln(4)/2` is `ln(2)`. */
function wholeFront(x) {
  const p = x.kind === '*' ? logParts(x) : null;
  if (!p || p[0].isInt || p[2].kind !== 'n') return x;
  const a = power(p[2], num(1n, p[0].d));
  return a.kind === 'n' ? mul(num(p[0].n), fn('log', a, p[1])) : x;
}

/** `ln(8)/ln(2)` is the logarithm of 8 with the base 2. */
function changeBase(x) {
  if (x.kind !== '*') return x;
  for (const low of x.args) {
    const b = low.kind === '^' && low.args[1].key === '-1' ? logParts(low.args[0]) : null;
    if (!b || !b[0].is(1) || letters(b[2]).length || evalf(b[2]) === 1) continue;
    for (const top of x.args) {
      const a = logParts(top);
      if (a && a[0].is(1) && a[1].key === b[1].key) return mul(...x.args.filter((t) => t !== low && t !== top), fn('log', a[2], b[2]));
    }
  }
  return x;
}

/** `ln(x^2/y)` as `2 ln(x) - ln(y)`, and the steps. It is true where every piece is above zero. */
export function splitLogs(e) {
  const pieces = (x) => {
    const p = x.kind === 'f' ? logParts(x) : null;
    if (!p) return x;
    const [top, low] = asFraction(p[2]);
    const parts = [...factorsOf(top).map((f) => [f, 1]), ...factorsOf(low).map((f) => [f, -1])];
    return add(...parts.filter(([f]) => f.key !== '1').map(([f, s]) => mul(num(s), fn('log', f, p[1]))));
  };
  const fronts = (x) => {
    const p = x.kind === 'f' ? logParts(x) : null;
    return p && p[2].kind === '^' ? mul(p[2].args[1], fn('log', p[2].args[0], p[1])) : x;
  };
  const one = mapParts(e, pieces);
  const two = expand(mapParts(one, fronts));
  const steps = [];
  if (one.key !== e.key) steps.push(['A product becomes a sum, and a quotient becomes a difference.', treeOf(one)]);
  if (two.key !== one.key) steps.push(['An exponent comes to the front.', treeOf(two)]);
  return [two, steps];
}

/** `2 ln(x) - ln(y)` as `ln(x^2/y)`, and the steps. */
export function joinLogs(typed) {
  const e = expand(typed);
  const parts = termsOf(e).map((t) => [t, logParts(t)]);
  const isBig = (p) => p && !p[0].abs().is(1);
  const into = parts.map(([t, p]) => (isBig(p) ? mul(num(p[0].sign), fn('log', power(p[2], num(p[0].abs())), p[1])) : t));
  const out = parts.length > 1 ? joinTheLogs(e) : add(...into);
  const steps = [];
  if (parts.some(([, p]) => isBig(p))) steps.push(['A number in front goes into the exponent.', treeOf(add(...into))]);
  if (parts.length > 1 && out.key !== e.key) steps.push(['A sum becomes a product, and a difference becomes a quotient.', treeOf(out)]);
  return [out, steps];
}

const tanAsRatio = (x) => (x.kind === 'f' && x.name === 'tan' ? div(fn('sin', x.args[0]), fn('cos', x.args[0])) : x);

/** `sin(pi - x)` as `sin(x)`: half and quarter turns next to a letter leave the brackets. */
function withoutTurns(e) {
  if (e.kind !== 'f' || !['sin', 'cos', 'tan'].includes(e.name) || e.args[0].kind !== '+') return e;
  for (const t of e.args[0].args) {
    const [c, rest] = splitCoef(t);
    const twice = c.mul(new Q(2));
    if (rest.key !== '#pi' || !twice.isInt) continue;
    const a = sub(e.args[0], t);
    let quarters = Number(twice.mod(new Q(4)).n);
    if (e.name === 'tan') return quarters % 2 ? neg(power(fn('tan', a), MINUS)) : fn('tan', a);
    if (e.name === 'cos') quarters = (quarters + 1) % 4; // a quarter turn ahead of the sine
    const turned = fn(quarters % 2 ? 'cos' : 'sin', a);
    return quarters >= 2 ? neg(turned) : turned;
  }
  return e;
}

/** The shortest of the forms SparkQuill knows how to write `e` in. */
export function simplify(typed) {
  if (has(typed, '#i')) {
    try {
      const [re, im] = partsOf(typed);
      return add(re, mul(im, power(num(-1), HALF)));
    } catch (err) {
      onlyThese(err, MathDomainError, MathLimitError);
    }
  }
  const names = new Set([...walk(typed)].filter((f) => f.kind === 'f').map((f) => f.name));
  let e = typed;
  if (['sin', 'cos', 'tan'].some((name) => names.has(name))) {
    if (trig.INVERSE.some((name) => names.has(name))) e = mapParts(e, trig.withoutInverse);
    e = mapParts(e, withoutTurns);
  }
  const forms = [() => expand(e), () => together(e)];
  if (e.kind !== 'n' && !letters(e).length) forms.push(() => clearRoot(e));
  if (names.has('sin') || names.has('cos')) {
    forms.push(
      () => squares(e, 'sin', 'cos'),
      () => squares(e, 'cos', 'sin'),
      () => mapParts(e, quotient),
    );
  }
  if (names.has('tan')) forms.push(() => expand(mapParts(e, tanAsRatio)));
  if (trig.hasAngles(e)) forms.push(() => trig.shorter(e));
  if (names.has('ln') || names.has('log')) {
    forms.push(
      () => mapParts(expand(e), joinTheLogs),
      () => mapParts(e, changeBase),
      () => mapParts(e, wholeFront),
    );
  }
  if (letters(e).length === 1 && !names.size) forms.push(() => factor(e));
  let best = e;
  for (const make of forms) {
    try {
      const f = make();
      if (size(f) < size(best)) best = f;
    } catch (err) {
      onlyThese(err, MathDomainError, MathLimitError);
    }
  }
  return best;
}

// --- solving ----------------------------------------------------------------

export const NEG_INF = neg(INF);
export const equation = (left, right, op = '=') => ['rel', op, treeOf(left), treeOf(right)];
const by = (c) => toText(treeOf(c));
const WORD_NONE = ['word', 'no solution'];
const PM_ZERO = ['num', '0'];

/** What solves an equation or inequality in one letter; the fields are those of the Python class. */
export class Solutions {
  constructor(letter, ranges = null) {
    this.letter = letter;
    this.exact = [];
    this.rounded = [];
    this.ranges = ranges;
    this.side = null; // an inequality with more letters: [sign, other side]
    this.everything = false;
    this.periodic = false;
    this.every = false; // complex numbers count as well
    this.same = false; // both sides are equal wherever they have a value
    this.complex = []; // rounded ones: [real part, imaginary part]
    this.start = ''; // what stood on the left when the right side was 0
    this.steps = [];
  }

  tree() {
    const x = ['sym', this.letter];
    if (this.everything) return ['word', 'all real numbers'];
    if (this.side) return ['rel', this.side[0], x, treeOf(this.side[1])];
    const gaps = this.same ? this.gaps() : [];
    if (gaps.length) return gaps.length === 1 ? gaps[0] : ['and', ...gaps];
    const out = this.ranges
      ? this.ranges.map((r) => rangeTree(x, ...r))
      : [
          ...this.exact.map((e) => ['rel', '=', x, treeOf(e)]),
          ...this.rounded.map((v) => ['rel', '=', x, numberTree(decimal(v))]),
          ...this.complex.map((v) => ['rel', '=', x, complexTree(...v)]),
        ];
    if (!out.length) return WORD_NONE;
    return out.length === 1 ? out[0] : ['or', ...out];
  }

  /** `x != 2` and so on when the ranges are all numbers but a few, else nothing. */
  gaps() {
    const rs = this.ranges;
    const isWhole = !this.everything && rs?.length > 1 && rs[0][0].key === NEG_INF.key && rs.at(-1)[1].key === '#inf';
    if (!isWhole || rs.some((r, i) => i && rs[i - 1][1].key !== r[0].key)) return [];
    return rs.slice(0, -1).map((r) => ['rel', '!=', ['sym', this.letter], treeOf(r[1])]);
  }
}

/** Two decimals as `1.5 - 2i`. */
export function complexTree(re, im) {
  const text = decimal(Math.abs(im));
  const size = text === '1' ? ['const', 'i'] : ['mul', numberTree(text), ['const', 'i']];
  const signed = im < 0 ? ['neg', size] : size;
  return Math.abs(re) > 1e-9 * Math.abs(im) ? ['add', numberTree(decimal(re)), signed] : signed;
}

/** A decimal such as `-1.5` or `2e-7` as a tree. */
export function numberTree(text) {
  if (text === 'undefined') return ['word', text];
  if (text[0] === '-') return ['neg', numberTree(text.slice(1))];
  if (text.includes('e')) {
    const [a, b] = text.split('e');
    return ['mul', ['num', a], ['pow', ['num', '10'], numberTree(b)]];
  }
  return text === 'inf' ? ['const', 'inf'] : ['num', text];
}

/** An end that was found as a decimal is shown as one. */
function endTree(e) {
  if (isNum(e) && e.q.d > 1000000n) {
    const text = decimal(evalf(e));
    if (Q.parse(text).cmp(e.q) === 0) return numberTree(text);
  }
  return treeOf(e);
}

export function rangeTree(x, low, high, lowIn, highIn) {
  const [a, b] = [endTree(low), endTree(high)];
  if (low.key === high.key) return ['rel', '=', x, a];
  if (low.key === NEG_INF.key) return ['rel', highIn ? '<=' : '<', x, b];
  if (high.key === '#inf') return ['rel', lowIn ? '>=' : '>', x, a];
  return ['rel', `${lowIn ? '<=' : '<'} ${highIn ? '<=' : '<'}`, a, x, b];
}

const gapOf = (a, b) => (a.key === b.key ? 0 : evalf(a) - evalf(b));

/** Ranges in order, with the ones that touch joined. */
export function mergeRanges(rs) {
  const out = [];
  for (const r of sortBy(rs, (v) => [evalf(v[0]), !v[2]])) {
    const a = out.at(-1);
    const gap = a ? gapOf(r[0], a[1]) : 1;
    if (gap < 0 || (gap === 0 && (a[3] || r[2]))) {
      const later = gapOf(r[1], a[1]);
      if (later > 0 || (later === 0 && r[3])) out[out.length - 1] = [a[0], r[1], a[2], r[3]];
    } else out.push(r);
  }
  return out;
}

/** What two lists of ranges have in common. */
export function shareRanges(a, b) {
  const out = [];
  for (const p of a) {
    for (const q of b) {
      const [dl, dh] = [gapOf(p[0], q[0]), gapOf(p[1], q[1])];
      const low = dl > 0 ? p : q;
      const high = dh < 0 ? p : q;
      const lowIn = dl === 0 ? p[2] && q[2] : low[2];
      const highIn = dh === 0 ? p[3] && q[3] : high[3];
      const gap = gapOf(high[1], low[0]);
      if (gap > 0 || (gap === 0 && lowIn && highIn)) out.push([low[0], high[1], lowIn, highIn]);
    }
  }
  return out;
}

const FLIP = { '<': '>', '>': '<', '<=': '>=', '>=': '<=' };

/** The school way to solve an equation or inequality of the first degree with plain numbers, or null. */
const bySize = (es) => sortBy(es, (s) => [s.key.length, s.key]);
const sumOf = (ts) => (ts.length === 1 ? treeOf(ts[0]) : ['add', ...ts.map(treeOf)]);

/** A product as what stands in front and its brackets, a power of a bracket written out. Null when it isn't that simple. */
function brackets(t) {
  const front = [];
  const sums = [];
  for (const f of t.kind === '*' ? t.args : [t]) {
    const isPower = f.kind === '^' && f.args[0].kind === '+' && isInt(f.args[1]);
    const base = isPower ? f.args[0] : f;
    const n = isPower ? Number(f.args[1].q.n) : 1;
    if (expand(base).key !== base.key || n > 6) return null;
    if (n < 0) return null;
    if (base.kind === '+') sums.push(...Array(n).fill(base));
    else front.push(f);
  }
  return [mul(...front), bySize(sums)];
}

/** How the brackets in `e` are multiplied out: every single product first, then the like terms. Empty when there is nothing to show. */
export function expandSteps(e) {
  const done = expand(e);
  const parts = writtenTerms(e).map(brackets);
  if (parts.includes(null) || !parts.some(([, sums]) => sums.length)) return [];
  if (parts.length > 1) {
    const raw = writtenTerms(e).flatMap((t) => writtenTerms(expand(t)));
    if (raw.length > MAX_TERMS) return [];
    const steps = [['Multiply out each product.', sumOf(raw)]];
    if (raw.length !== writtenTerms(done).length) steps.push(['Collect like terms.', treeOf(done)]);
    return inOrder(steps, done);
  }
  let [front, rest] = parts[0];
  if (rest.length > 3 && writtenTerms(rest[0]).length === 2 && new Set(rest.map((s) => s.key)).size === 1) {
    return inOrder(binomialSteps(front, rest[0], rest.length), done);
  }
  const steps = [];
  const put = (say, ...now) => {
    const fs = [...(front.key === '1' ? [] : [treeOf(front)]), ...now, ...rest.map(treeOf)];
    steps.push([say, fs.length === 1 ? fs[0] : ['mul', ...fs]]);
  };
  if (rest.length !== new Set(rest.map((s) => s.key)).size) put('Write the power as a product.');
  let now;
  [now, ...rest] = rest;
  while (rest.length) {
    const next = writtenTerms(rest[0]);
    const raw = writtenTerms(now).flatMap((a) => next.map((b) => mul(a, b)));
    now = add(...raw);
    rest = rest.slice(1);
    if (raw.length > MAX_TERMS || raw.some((t) => t.kind === '+') || expand(now).key !== now.key) return [];
    put('Multiply every term of one bracket by every term of the other.', sumOf(raw));
    if (raw.length !== writtenTerms(now).length) put('Collect like terms.', treeOf(now));
  }
  if (front.key !== '1') {
    const raw = writtenTerms(now).map((t) => mul(front, t));
    const say = `Multiply every term by ${by(front)}.`;
    front = ONE;
    put(say, sumOf(raw));
  }
  return inOrder(steps, done);
}

/** A high power of two terms with a row of Pascal's triangle. */
function binomialSteps(front, base, n) {
  const [a, b] = writtenTerms(base);
  const row = [1];
  for (let k = 0; k < n; k += 1) row.push((row[k] * (n - k)) / (k + 1));
  const term = (c, k) => {
    const fs = c > 1 ? [['num', String(c)]] : [];
    for (const [f, m] of [
      [a, n - k],
      [b, k],
    ]) {
      if (m && f.key !== '1') fs.push(m === 1 ? treeOf(f) : ['pow', treeOf(f), ['num', String(m)]]);
    }
    if (fs.length > 1) return ['mul', ...fs];
    return fs[0] || ['num', '1'];
  };
  const raw = row.map((c, k) => mul(num(c), power(a, num(n - k)), power(b, num(k))));
  const words = `Row ${n} of Pascal's triangle is ${row.join(', ')}. The powers of ${by(a)} go down from ${n}, and the powers of ${by(b)} go up from 0.`;
  const steps = [
    [words, ['add', ...row.map(term)]],
    ['Work out each term.', sumOf(raw)],
  ];
  if (front.key !== '1') steps.push([`Multiply every term by ${by(front)}.`, sumOf(raw.map((t) => mul(front, t)))]);
  return steps;
}

/** The steps, ending with the result as it is written. */
function inOrder(steps, done) {
  const last = treeOf(done);
  const end = steps.at(-1);
  if (toText(end[1]) === toText(last)) return steps;
  if (writtenTerms(done).length < 3) end[1] = last;
  else steps.push(['Put the terms in order.', last]);
  return steps;
}

/** Long division, one line for each term of the quotient. */
export function divisionSteps(p, q, x) {
  const [whole, rest] = polyDiv(p, q);
  if (p.length < q.length || whole.filter((c) => c.sign).length > MAX_TERMS) return [];
  const steps = [];
  const one = (c, k) => polyExpr([...Array(k).fill(Q0), c], x);
  const top = q.length - 1;
  let left = p;
  for (let k = whole.length - 1; k >= 0; k -= 1) {
    const c = whole[k];
    if (!c.sign) continue;
    const take = polyMul([...Array(k).fill(Q0), c], q);
    left = trim(left.map((v, i) => (i < take.length ? v.sub(take[i]) : v)));
    const t = by(one(c, k));
    steps.push([
      `${by(one(c.mul(q[top]), top + k))} divided by ${by(one(q[top], top))} is ${t}. Subtract ${t} times the divisor, which is ${by(polyExpr(take, x))}. This is left:`,
      treeOf(polyExpr(left, x)),
    ]);
  }
  const product = ['mul', treeOf(polyExpr(q, x)), treeOf(polyExpr(whole, x))];
  const all = isNilPoly(rest) ? product : ['add', product, treeOf(polyExpr(rest, x))];
  steps.push(['Check: the divisor times the quotient, plus the remainder, is what you started with.', ['rel', '=', treeOf(polyExpr(p, x)), all]]);
  return steps;
}

export function linearSteps(left, right, x, op = '=') {
  let a = polyOf(left, x);
  let b = polyOf(right, x);
  if (!a || !b || (a.length !== b.length && Math.max(a.length, b.length) > 2) || a.slice(2).some((c, i) => c.cmp(b[i + 2]))) return null;
  const steps = [];
  const put = (text) => steps.push([text, equation(polyExpr(a, x), polyExpr(b, x), op)]);
  if (polyExpr(a, x).key !== left.key || polyExpr(b, x).key !== right.key) put('Multiply out the brackets and collect like terms.');
  const shared = [Q0, Q0, ...a.slice(2)];
  a = [...a, Q0].slice(0, 2);
  b = [...b, Q0].slice(0, 2);
  if (shared.length > 2) put(`${by(polyExpr(shared, x))} is on both sides, so take it away.`);
  const low = new Q([...a, ...b].reduce((m, c) => (m * c.d) / gcdBig(m, c.d), 1n));
  if (!low.is(1) && (!a[1].isInt || !b[1].isInt) && (a[0].sign || b[1].sign)) {
    a = a.map((c) => c.mul(low));
    b = b.map((c) => c.mul(low));
    put(`Multiply both sides by ${low} to clear the fractions.`);
  }
  const move = (c, what) => put(`${c.sign > 0 ? 'Subtract' : 'Add'} ${what} ${c.sign > 0 ? 'from' : 'to'} both sides.`);
  if (b[1].sign) {
    if (!a[1].sign && !a[0].sign) {
      [a, b] = [b, a];
      op = FLIP[op] || op;
      put('Swap the sides.');
    } else {
      const c = b[1];
      [a, b] = [
        [a[0], a[1].sub(c)],
        [b[0], Q0],
      ];
      move(c, by(mul(num(c.abs()), sym(x))));
    }
  }
  if (!a[1].sign) return steps;
  if (a[0].sign) {
    const c = a[0];
    [a, b] = [
      [Q0, a[1]],
      [b[0].sub(c), Q0],
    ];
    move(c, by(num(c.abs())));
  }
  const c = a[1];
  if (!c.is(1)) {
    const turned = c.sign < 0 && Object.hasOwn(FLIP, op);
    [a, b] = [
      [Q0, Q1],
      [b[0].div(c), Q0],
    ];
    if (turned) op = FLIP[op];
    const more = turned ? ' A negative number turns the sign around.' : '';
    if (absBig(c.n) === 1n && !c.isInt) put(`Multiply both sides by ${by(num(Q1.div(c)))}.${more}`);
    else put(`Divide both sides by ${by(num(c))}.${more}`);
  }
  return steps;
}

/** `-3 <= 2x + 1 < 7`, solved in all three parts at once. */
export function chainSteps(low, middle, high, signs, x) {
  let [a, b] = [polyOf(low, x), polyOf(high, x)];
  let m = polyOf(middle, x);
  let ops = signs;
  if (ops[0][0] !== ops[1][0] || !'<>'.includes(ops[0][0]) || !m || m.length !== 2 || !a || !b || a.length > 1 || b.length > 1) return null;
  [a, b] = [a[0], b[0]];
  const steps = [];
  const put = (text) => steps.push([text, ['rel', ops.join(' '), treeOf(num(a)), treeOf(polyExpr(m, x)), treeOf(num(b))]]);
  if (polyExpr(m, x).key !== middle.key) put('Multiply out the brackets and collect like terms.');
  if (m[0].sign) {
    const c = m[0];
    [a, b, m] = [a.sub(c), b.sub(c), [Q0, m[1]]];
    put(`${c.sign > 0 ? 'Subtract' : 'Add'} ${by(num(c.abs()))} ${c.sign > 0 ? 'from' : 'to'} all three parts.`);
  }
  const c = m[1];
  if (!c.is(1)) {
    [a, b, m] = [a.div(c), b.div(c), [Q0, Q1]];
    if (c.sign < 0) ops = ops.map((op) => FLIP[op]);
    const more = c.sign < 0 ? ' A negative number turns the signs around.' : '';
    const isUnit = !c.isInt && absBig(c.n) === 1n;
    put(`${isUnit ? `Multiply all three parts by ${by(num(Q1.div(c)))}` : `Divide all three parts by ${by(num(c))}`}.${more}`);
  }
  if (ops[0][0] === '>') {
    [a, b, ops] = [b, a, [FLIP[ops[1]], FLIP[ops[0]]]];
    put('Read it from the smaller number to the larger one.');
  }
  return steps;
}

export function pickLetter(e, wanted = null) {
  if (wanted) return wanted;
  const names = letters(e);
  if (names.length === 1) return names[0];
  if (!names.length || names.includes('x')) return 'x';
  throw new MathSyntaxError('There are several letters.', { hint: 'Say which one to solve for, such as solve(a*b = c, b).' });
}

/** Every real solution of `left = right`, exactly where that is possible. */
export function solve(left, right, wanted = null) {
  const f = sub(left, right);
  const x = pickLetter(f, wanted);
  const out = new Solutions(x);
  let d = expand(f);
  if (!has(d, x)) {
    out.everything = isZero(d);
    if (has(f, x) && !out.everything) out.steps.push([`Every ${x} cancels out.`, equation(d, ZERO)]);
    if (out.everything) alwaysEqual(left, right, x, out);
    else out.steps.push(['What is left is never true.', null]);
    return out;
  }
  const lines = linearSteps(left, right, x);
  if (lines) {
    const p = polyOf(d, x);
    out.exact = [num(p[0].div(p[1]).neg())];
    out.steps = lines;
    return out;
  }
  if (trig.hasAngles(d) && trig.isNothing(f)) {
    alwaysEqual(left, right, x, out);
    return out;
  }
  if (trig.hasAngles(d) && trig.equationAnswers(left, right, x, out)) {
    const [found, isDropped] = trig.tidyFamilies(out.exact.map(trig.tidyLine), f, x, (e) => fits(left, right, x, e));
    out.exact = found;
    if (isDropped) out.steps.push(['Leave out the angles where a side has no value.', out.tree()]);
    else if (found.length && !(out.steps.at(-1)[1] && toText(out.steps.at(-1)[1]) === toText(out.tree()))) {
      out.steps.push([`So these are all values of ${x}.`, out.tree()]);
    }
    return out;
  }
  const both = has(left, x) && has(right, x) ? sameBase(left, right, x, out) : null;
  if (both) {
    const inner = solve(...both, x);
    inner.steps.unshift(...out.steps);
    return inner;
  }
  const cleared = clearFractions(left, right, x, out);
  if (cleared) {
    if (cleared[0].key === cleared[1].key) {
      alwaysEqual(left, right, x, out);
      return out;
    }
    const inner = solve(...cleared, x);
    out.steps.push(...inner.steps);
    for (const e of inner.exact) {
      if (fits(left, right, x, e)) out.exact.push(e);
      else out.steps.push([`${x} = ${by(e)} makes a denominator 0, so it is left out.`, null]);
    }
    out.rounded = inner.rounded.filter((v) => fitsFloat(left, right, x, v));
    return out;
  }
  if (logEquation(left, right, x, out) || twoBases(left, right, x, out)) return out;
  let [top, low] = asFraction(f);
  if (has(low, x)) {
    if (letters(f).length === 1) [top, low] = asFraction(together(f));
    out.steps.push(['Bring everything to one side, over one denominator.', equation(div(top, low), ZERO)]);
    out.steps.push(['A fraction is zero when its top is zero.', equation(expand(top), ZERO)]);
  }
  const p = has(low, x) ? null : polyOf(d, x);
  const roots = p && p.length === 3 ? oneSquare(left, right, x, out) : null;
  if (roots) {
    out.exact = roots;
    return out;
  }
  if (p && right.key !== '0' && p.slice(1, -1).some((c) => c.sign)) {
    if (p.at(-1).sign < 0) d = top = expand(neg(d)); // the other side is the better one to bring it to
    out.steps.push(['Bring everything to one side.', equation(d, ZERO)]);
  }
  if (right.key === '0') out.start = left.key;
  const once = has(low, x) || polyOf(top, x) || coefficients(top, x) ? null : inOnePlace(left, right, x);
  for (const e of once ? undo(...once, x, out, 0) : zerosOf(top, x, out)) {
    if (has(e, '#i')) continue;
    if (!fits(left, right, x, e)) out.steps.push([`${x} = ${by(e)} does not work in the original equation, so it is left out.`, null]);
    else if (out.exact.every((k) => k.key !== e.key)) out.exact.push(e);
  }
  out.exact = sortBy(out.exact, (e) => [letters(e).length ? Infinity : evalf(e), e.key]);
  if (out.periodic) {
    out.exact = out.exact.map(trig.tidyLine);
    const [fewer] = out.exact.length > 1 ? trig.tidyFamilies(out.exact, f, x, (e) => fits(left, right, x, e)) : [out.exact];
    if (fewer.length < out.exact.length) {
      out.exact = fewer;
      out.steps.push(['Angles that are half a turn apart go on one line.', out.tree()]);
    }
  }
  out.rounded = out.rounded.filter((v) => fitsFloat(left, right, x, v)).sort((a, b) => a - b);
  return out;
}

const sameTree = (a, b) => JSON.stringify(a) === JSON.stringify(b);

/** Solve an equation where every `x` is inside a logarithm, when these can be put together into one. */
function logEquation(left, right, x, out) {
  const isLog = (t) => t.kind === 'f' && (t.name === 'ln' || t.name === 'log') && has(t, x);
  if (![...walk(sub(left, right))].some(isLog) || inOnePlace(left, right, x)) return false;
  let logs = [];
  let rest = ZERO;
  let base = null;
  for (const t of termsOf(expand(sub(left, right)))) {
    let p = logParts(t);
    if (p && p[1].kind === 'n') {
      const [b, k] = rootBase(p[1].q);
      p = [p[0].div(new Q(k)), num(b), p[2]];
    }
    const inside = has(t, x);
    if (p && (p[1].key === E.key || p[1].kind === 'n') && (inside || !base || base.key === p[1].key)) {
      logs.push(p);
      if (inside) {
        if (has(p[1], x) || (base && base.key !== p[1].key)) return false;
        [, base] = p;
      }
    } else if (inside) return false;
    else rest = sub(rest, t);
  }
  if (!base) return false;
  for (const [c, b, a] of logs) if (b.key !== base.key) rest = sub(rest, mul(num(c), fn('log', a, b)));
  logs = logs.filter((p) => p[1].key === base.key);
  const times = new Q(logs.reduce((all, [c]) => (all * c.d) / gcdBig(all, c.d), 1n));
  const twelve = new Q(12);
  if (logs.some(([c]) => c.mul(times).abs().cmp(twelve) > 0)) return false;
  let top = mul(...logs.filter(([c]) => c.sign > 0).map(([c, , a]) => power(a, num(c.mul(times)))));
  let low = mul(...logs.filter(([c]) => c.sign < 0).map(([c, , a]) => power(a, num(c.mul(times).neg()))));
  rest = simplify(mul(num(times), rest));
  if (!has(top, x)) [top, low, rest] = [low, top, simplify(neg(rest))];
  const say = (text, tree = null) => out.steps.push([text, tree]);
  if (!times.is(1)) say(`Multiply both sides by ${times}, and write every logarithm with the base ${by(base)}.`);
  let pair = [top, low];
  if (rest.key !== '0') {
    const whole = div(top, low);
    if (!letters(whole).length && evalf(whole) <= 0) {
      say(`No ${x} makes everything inside the logarithms larger than 0.`);
      return true;
    }
    if (logs.length > 1) say('Put the logarithms together.', equation(fn('log', div(top, low), base), rest));
    const value = power(base, rest);
    say(`Raise ${by(base)} to both sides.`, equation(div(top, low), value));
    pair = [top, mul(value, low)];
    if (low.key !== '1') say(`Multiply both sides by ${by(low)}.`, equation(...pair));
  } else if (low.key !== '1') {
    const both = equation(fn('log', top, base), fn('log', low, base));
    if (!sameTree(both, equation(left, right))) say('Put the logarithms on each side together.', both);
    say('The logarithms are equal, so what is inside is equal, too.', equation(top, low));
  } else {
    say('Put the logarithms together.', equation(fn('log', top, base), ZERO));
    say('Only the logarithm of 1 is 0.', equation(top, ONE));
  }
  const inner = solve(...pair, x);
  if (inner.periodic) throw unsolved();
  const last = out.steps.at(-1)[1];
  out.steps.push(...inner.steps.filter((s) => !sameTree(s[1], last)));
  if (inner.everything || inner.same) {
    out.steps = [];
    alwaysEqual(left, right, x, out);
    return true;
  }
  const inside = [...walk(left), ...walk(right)].filter(isLog).map((t) => t.args[0]);
  for (const e of inner.exact) {
    if (letters(e).length || inside.every((t) => evalf(subs(t, { [x]: e })) > 1e-12)) out.exact.push(e);
    else say(`${x} = ${by(e)} is left out: it would need the logarithm of a number that is not above 0.`);
  }
  out.rounded = inner.rounded.filter((v) => inside.every((t) => evalf(t, { [x]: v }) > 1e-9));
  return true;
}

/** Solve `5 * 2^x = 3^(x + 1)`: one product of powers on each side, with `x` in the exponents only. */
function twoBases(first, second, x, out) {
  let [left, right] = [first, second];
  const f = sub(left, right);
  if (letters(f).join() !== x || inOnePlace(left, right, x) || ![...walk(f)].some((t) => t.kind === '^' && has(t.args[1], x))) return false;
  if (left.kind === '+' || right.kind === '+' || right.key === '0') {
    const ts = termsOf(expand(f));
    if (ts.length !== 2) return false;
    [left, right] = [ts[0], neg(ts[1])];
    if (splitCoef(left)[0].sign < 0) [left, right] = [neg(left), neg(right)];
  }
  const sides = [];
  for (const side of [left, right]) {
    let total = ZERO;
    for (const t of factorsOf(side)) {
      if (has(t, x)) {
        if (t.kind !== '^' || has(t.args[0], x)) return false;
        total = add(total, mul(t.args[1], fn('ln', t.args[0])));
      } else if (evalf(t) <= 0) return false;
      else total = add(total, fn('ln', t));
    }
    sides.push(total);
  }
  const cs = coefficients(expand(sub(...sides)), x);
  if (!cs || cs.length !== 2 || Math.abs(evalf(cs[1])) < 1e-12) return false;
  const turn = evalf(simplify(cs[1])) < 0;
  const a = simplify(turn ? neg(cs[1]) : cs[1]);
  const b = simplify(turn ? cs[0] : neg(cs[0]));
  out.steps.push(['Take the logarithm of both sides, and bring the exponents to the front.', equation(...sides)]);
  out.steps.push([`Bring everything with ${x} to one side.`, equation(mul(sym(x), a), b)]);
  const e = div(b, a);
  out.steps.push([`Divide both sides by ${by(a)}.`, equation(sym(x), e)]);
  out.exact = [e];
  return true;
}

/** Both sides are the same: every number solves it, if both sides have a value there. */
function alwaysEqual(left, right, x, out) {
  let marks = [];
  try {
    const names = letters(add(left, right));
    if (names.length === 1 && names[0] === x) marks = borders([left, right], x);
  } catch (err) {
    onlyThese(err, MathDomainError, MathLimitError, MathUnsolvedError);
    marks = [];
  }
  if (marks.some(([e]) => letters(e).length)) marks = []; // it repeats forever
  const runs = [left, right].map((side) => compileReal(side));
  const hasValue = (v) => {
    try {
      return runs.every((run) => !Number.isNaN(run({ [x]: v })));
    } catch (err) {
      onlyThese(err, MathDomainError);
      return false;
    }
  };
  const points = marks.map(([e, may]) => [e, may && fits(left, right, x, e)]);
  const found = rangesOf(
    sortBy(points, (m) => evalf(m[0])),
    hasValue,
  );
  out.everything = !marks.length || (found.length === 1 && found[0][0].key === NEG_INF.key && found[0][1].key === '#inf');
  if (out.everything) {
    const broken = trig.hasAngles(add(left, right)) && (trig.mayBreak(left) || trig.mayBreak(right));
    out.steps.push([broken ? 'Both sides are equal wherever they have a value.' : 'Both sides are always equal.', null]);
    return;
  }
  out.same = true;
  out.ranges = found;
  out.steps.push(['Both sides are equal wherever they have a value.', null]);
}

/** Both sides times the common denominator, when there is an `x` below a line and nothing but polynomials. */
function clearFractions(left, right, x, out) {
  const names = letters(sub(left, right));
  if (names.length !== 1 || names[0] !== x) return null;
  let common = [Q1];
  let size = 1n;
  const sides = [];
  for (const side of [left, right]) {
    const parts = [];
    for (const t of side.kind === '+' ? side.args : [side]) {
      const [top, low] = asFraction(t);
      const [p, d] = [polyOf(expand(top), x), polyOf(expand(low), x)];
      if (!p || !d || isNilPoly(d)) return null;
      const [c, q] = primitive(d);
      const above = p.map((k) => k.div(c));
      common = primitive(polyMul(common, polyDiv(q, polyGcd(common, q))[0]))[1];
      for (const k of above) size = (size * k.d) / gcdBig(size, k.d);
      parts.push([above, q]);
    }
    sides.push(parts);
  }
  if (common.length === 1) return null;
  const zeros = solve(polyExpr(common, x), ZERO, x);
  const bad = [...zeros.exact.map(by), ...zeros.rounded.map((v) => decimal(v))];
  if (bad.length) out.steps.push([`${x} can't be ${bad.join(' or ')}, because a denominator would be 0.`, null]);
  const both = sides.map((parts) =>
    expand(
      parts.reduce(
        (total, [p, q]) =>
          add(
            total,
            polyExpr(
              polyMul(p, polyDiv(common, q)[0]).map((k) => k.mul(new Q(size))),
              x,
            ),
          ),
        ZERO,
      ),
    ),
  );
  const times = mul(num(size), factor(polyExpr(common, x)));
  out.steps.push([`Multiply both sides by the common denominator, ${toText(treeOf(times))}.`, equation(...both)]);
  return both;
}

/** The side with the only `x` first, when there is one. */
function inOnePlace(left, right, x) {
  const [a, b] = [left, right].map((e) => [...walk(e)].filter((t) => t.key === x).length);
  if (a + b !== 1) return null;
  return a ? [left, right] : [right, left];
}

function fits(left, right, x, e) {
  if (has(e, '#i')) return false;
  try {
    const [a, b] = [subs(left, { [x]: e }), subs(right, { [x]: e })];
    const names = letters(e);
    if (names.length) return names.length !== 1 || names[0] !== 'n' || sameValue(subs(a, { n: num(2) }), subs(b, { n: num(2) }));
    return sameValue(a, b) && !has(a, '#i');
  } catch (err) {
    onlyThese(err, MathDomainError);
    return false;
  }
}

function hasValueAt(left, right, x, e) {
  try {
    return ![left, right].some((side) => has(subs(side, { [x]: e }), '#i'));
  } catch (err) {
    onlyThese(err, MathDomainError);
    return false;
  }
}

function fitsFloat(left, right, x, v) {
  try {
    const [a, b] = [evalf(left, { [x]: v }), evalf(right, { [x]: v })];
    return Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(a), Math.abs(b));
  } catch (err) {
    onlyThese(err, MathDomainError);
    return false;
  }
}

const unsolved = () => new MathUnsolvedError('SparkQuill has no exact method for this equation.', { hint: 'Try nsolve, or draw it.' });

/** The exponent of `e` over the exponent of `t` when they are powers of the same base. */
/** The exponent of `b^(2x + 1)` as the part without `x` and the part with it. */
function splitExponent(e, x) {
  const parts = termsOf(expand(e.args[1]));
  return [add(...parts.filter((t) => !has(t, x))), add(...parts.filter((t) => has(t, x)))];
}

function ratio(e, t) {
  if (e.args[0].key !== t.args[0].key) return null;
  const [a, b] = [splitCoef(e.args[1]), splitCoef(t.args[1])];
  return a[1].key === b[1].key ? a[0].div(b[0]) : null;
}

/** What makes `f` zero, as it stands or as a product. */
function zerosOf(f, x, out) {
  const [steps, rounded] = [out.steps.length, out.rounded.length];
  try {
    return solveZero(f, x, out, 0);
  } catch (err) {
    onlyThese(err, MathUnsolvedError);
    const names = letters(f);
    const g = names.length === 1 && names[0] === x ? factor(f) : f;
    if (g.kind !== '*' || g.key === f.key) throw err;
    out.steps.length = steps;
    out.rounded.length = rounded;
    out.steps.push(['Factor it.', equation(g, ZERO)]);
    return solveZero(g, x, out, 0);
  }
}

/** What makes `f` zero. Decimals go into `out.rounded`. */
export function solveZero(f, x, out, depth) {
  if (depth > 6) throw unsolved();
  const p = polyOf(f, x);
  if (p) return solvePoly(p, x, out);
  const cs = coefficients(f, x);
  if (cs && cs.length === 2) {
    const turn = !letters(cs[1]).length && evalf(cs[1]) < 0;
    const e = simplify(turn ? div(expand(cs[0]), expand(neg(cs[1]))) : div(expand(neg(cs[0])), cs[1]));
    out.steps.push([`Get ${x} on its own.`, equation(sym(x), e)]);
    return [e];
  }
  if (cs && cs.length === 3) return quadratic(cs[2], cs[1], cs[0], x, out);
  if (f.kind === '*') {
    out.steps.push(['A product is zero when one of its factors is zero.', null]);
    return f.args.filter((g) => has(g, x)).flatMap((g) => solveZero(g.kind === '^' && isNum(g.args[1]) ? g.args[0] : g, x, out, depth + 1));
  }
  const pieces = [...walk(f)];
  // x in one place only: undo what is done to it, from the outside in
  if (pieces.filter((t) => t.key === x).length === 1) return undo(f, ZERO, x, out, depth);
  const cases = absCases(f, x, out);
  if (cases) {
    return cases.flatMap((g) => {
      if (has(g, x)) return solveZero(g, x, out, depth + 1);
      if (isZero(g)) throw new MathUnsolvedError('This equation is true for a whole range of numbers.', { hint: 'Draw both sides to see where they meet.' });
      return [];
    });
  }
  // 4^x and 2^x are powers of the same number
  const isPowerOf = (t) => t.kind === '^' && has(t.args[1], x) && t.args[0].kind === 'n' && t.args[0].q.sign > 0;
  const powers = pieces.filter(isPowerOf);
  const roots = new Map(powers.map((t) => rootBase(t.args[0].q)[0]).map((b) => [String(b), b]));
  if (roots.size === 1 && new Set(powers.map((t) => t.args[0].key)).size > 1) {
    const root = num([...roots.values()][0]);
    const g = mapParts(f, (e) => (isPowerOf(e) ? power(root, expand(mul(num(rootBase(e.args[0].q)[1]), e.args[1]))) : e));
    if (g.key !== f.key) {
      out.steps.push([`Write every power with the base ${by(root)}.`, equation(g, ZERO)]);
      return solveZero(g, x, out, depth + 1);
    }
  }
  // 3^(x + 1) is 3 * 3^x
  const g1 = expand(
    mapParts(f, (e) => {
      if (e.kind !== '^' || e.args[1].kind !== '+' || !has(e.args[1], x) || has(e.args[0], x)) return e;
      return mul(...splitExponent(e, x).map((n) => power(e.args[0], n)));
    }),
  );
  if (g1.key !== f.key) {
    out.steps.push(['A sum in an exponent is a product of powers.', equation(g1, ZERO)]);
    return solveZero(g1, x, out, depth + 1);
  }
  // the same piece everywhere: solve for the piece first
  const found = new Map(pieces.filter((t) => (t.kind === 'f' || t.kind === '^') && has(t, x)).map((t) => [t.key, t]));
  for (let t of sortBy([...found.values()], (v) => [-v.key.length, v.key])) {
    const u = sym('u');
    let g = subs(f, { [t.key]: u });
    const isPower = t.kind === '^';
    if (isPower && !isNum(t.args[1])) {
      // e^(2x) is (e^x)^2
      const shared = power(t.args[0], splitExponent(t, x)[1]);
      t = shared;
      const holds = (e) => e.kind === '^' && has(e.args[1], x);
      const inShared = (e) => ratio(power(e.args[0], splitExponent(e, x)[1]), shared);
      if (shared.kind !== '^' || pieces.some((e) => holds(e) && !(inShared(e) || Q1).isInt)) continue;
      g = mapParts(f, (e) => {
        const k = holds(e) ? inShared(e) : null;
        return k && k.sign ? mul(power(e.args[0], splitExponent(e, x)[0]), power(u, num(k))) : e;
      });
    } else if (isPower && !t.args[1].q.isInt) {
      if (t.args[0].key === x) {
        const isPiece = (e) => e.kind === '^' && isNum(e.args[1]) && e.args[0].key === x;
        const d = [...walk(f)].filter(isPiece).reduce((all, e) => (all * e.args[1].q.d) / gcdBig(all, e.args[1].q.d), 1n);
        g = mapParts(f, (e) => (isPiece(e) ? power(u, num(e.args[1].q.mul(new Q(d)))) : e));
        g = expand(subs(g, { [x]: power(u, num(d)) }));
        t = power(sym(x), num(1n, d));
      } else {
        g = t.args[1].key === '1/2' ? isolateRoot(f, t, x, out) : null;
        if (g) return solveZero(g, x, out, depth + 1);
        if (t.args[1].key === '1/2') continue;
        g = subs(f, { [t.key]: u });
      }
    }
    if (has(g, x) || !has(g, 'u')) continue;
    out.steps.push([`Write u for ${by(t)}.`, equation(g, ZERO)]);
    const inner = new Solutions('u');
    const values = [];
    for (const v of solveZero(expand(g), 'u', inner, depth + 1)) {
      if (has(v, '#i')) continue;
      out.steps.push([`u = ${by(v)}, so:`, equation(t, v)]);
      values.push(...undo(t, v, x, out, depth + 1));
    }
    if (inner.rounded.length) throw unsolved();
    return values;
  }
  const [top, low] = asFraction(together(f));
  if (has(low, x) && top.key !== f.key) return solveZero(expand(top), x, out, depth + 1);
  throw unsolved();
}

/** `|a| = |b|`, or an absolute value next to another x: the two equations without that absolute value, or null. */
function absCases(f, x, out) {
  const found = new Map([...walk(f)].filter((t) => t.kind === 'f' && t.name === 'abs' && has(t, x)).map((t) => [t.key, t]));
  if (!found.size) return null;
  if (f.kind === '+' && f.args.length === 2) {
    const [[c, p], [d, q]] = f.args.map(splitCoef);
    if (c.add(d).sign === 0 && found.has(p.key) && found.has(q.key)) {
      const [a, b] = [p.args[0], q.args[0]];
      out.steps.push(['Two absolute values are equal when what is inside is the same or opposite.', ['or', equation(a, b), equation(a, neg(b))]]);
      return [expand(sub(a, b)), expand(add(a, b))];
    }
  }
  const [t] = sortBy([...found.values()], (v) => [-v.key.length, v.key]);
  if (!has(subs(f, { [t.key]: sym('u') }), x)) return null;
  const cases = [t.args[0], neg(t.args[0])].map((a) => expand(subs(f, { [t.key]: a })));
  out.steps.push([`${by(t)} is what is inside or its opposite, so there are two cases.`, ['or', ...cases.map((g) => equation(g, ZERO))]]);
  return cases;
}

/** `a*sqrt(u) + b = 0` squared: `a^2*u - b^2`. */
function isolateRoot(f, root, x, out) {
  const cs = coefficients(subs(f, { [root.key]: sym('u') }), 'u');
  if (!cs || cs.length !== 2) return null;
  if (isNum(cs[1])) out.steps.push(['Get the root on its own.', equation(root, expand(div(neg(cs[0]), cs[1])))]);
  let g = expand(sub(expand(mul(cs[1], cs[1], root.args[0])), expand(mul(cs[0], cs[0]))));
  const p = polyOf(g, x);
  if (p && p.at(-1).sign < 0) g = neg(g);
  out.steps.push(["Square both sides. This can add answers that don't work, so check at the end.", equation(expand(g), ZERO)]);
  return expand(g);
}

/** Every solution of a polynomial equation, complex ones included, and a note on those that count more than once. */
export function allZeros(left, right, wanted = null) {
  const d = expand(sub(left, right));
  const x = pickLetter(d, wanted);
  const p = polyOf(d, x);
  if (!p) throw new MathUnsolvedError('This needs a polynomial with numbers, such as x^3 - 8.');
  if (p.length < 2) throw new MathUnsolvedError(p.length && p[0].sign ? 'A number on its own has no zeros to look for.' : 'Here, every number is a zero.');
  const out = new Solutions(x);
  out.every = true;
  if (right.key === '0') out.start = left.key;
  else out.steps.push(['Bring everything to one side.', equation(d, ZERO)]);
  const found = new Map(solvePoly(p, x, out).map((e) => [e.key, e]));
  const place = (e) => [has(e, '#i') ? 1 : 0, ...partsOf(e).map((v) => Number(evalf(simplify(v)).toFixed(9)))];
  out.exact = sortBy([...found.values()], place);
  out.rounded.sort((a, b) => a - b);
  const more = factorPoly(p)[1]
    .filter(([, k]) => k > 1)
    .map(([f, k]) => {
      const often = k === 2 ? 'twice' : `${k} times`;
      const which = f.length === 2 ? 'its zero counts' : 'each of its zeros counts';
      return `The factor ${toText(treeOf(polyExpr(f, x)))} is there ${often}, so ${which} ${often}.`;
    });
  return [out, more.join(' ')];
}

function solvePoly(p, x, out) {
  if (p.length === 1) return [];
  if (p.length === 2) {
    const e = num(p[0].div(p[1]).neg());
    out.steps.push([`Get ${x} on its own.`, equation(sym(x), e)]);
    return [e];
  }
  const [c, fs] = factorPoly(p);
  if (p.length === 3 && ((p[0].sign && !p[1].sign) || (fs.length === 1 && fs[0][1] === 1))) return quadratic(num(p[2]), num(p[1]), num(p[0]), x, out);
  if (fs.length > 1 || fs[0][1] > 1) {
    const zeros = fs.map(([f]) => equation(polyExpr(f, x), ZERO));
    const whole = mul(num(c), ...fs.map(([f, k]) => power(polyExpr(f, x), num(k))));
    if (whole.key !== out.start) {
      const how = polyFactorSteps(p, x).map(([say, t]) => [say, ['rel', '=', t, ['num', '0']]]);
      out.steps.push(...(how.length ? how : [['Factor it.', equation(whole, ZERO)]]));
    }
    out.steps.push(['A product is zero when one of its factors is zero.', zeros.length > 1 ? ['or', ...zeros] : zeros[0]]);
  }
  return fs.flatMap(([f]) => {
    if (f.length === 2) return [num(f[0].div(f[1]).neg())];
    return f.length === 3 ? quadratic(num(f[2]), num(f[1]), num(f[0]), x, out) : solveHigh(f, x, out);
  });
}

const gcd = (a, b) => (b ? gcd(b, a % b) : a);

/** An irreducible factor of degree 3 or more. */
function solveHigh(f, x, out) {
  const n = f.length - 1;
  const step = f.reduce((g, c, k) => (c.sign && k ? gcd(g, k) : g), 0);
  if (step === n) {
    // a*x^n + c
    const v = f[0].div(f.at(-1)).neg();
    if (out.every) return n < 5 ? allRoots(v, n, x, out) : asDecimals(f, out);
    if (n % 2 === 0 && v.sign < 0) return [];
    const r = power(num(v), num(1, n));
    out.steps.push([`Take the ${ordinal(n)} root of both sides.`, equation(power(sym(x), num(n)), num(v))]);
    return n % 2 ? [r] : [neg(r), r];
  }
  const real = () => step === 2 && f[step].mul(f[step]).cmp(f[0].mul(f[n]).mul(new Q(4))) >= 0;
  if (step > 1 && n / step === 2 && (!out.every || real())) {
    out.steps.push([`This is a quadratic in ${x}^${step}.`, equation(polyExpr(f, x), ZERO)]);
    return quadratic(num(f[2 * step]), num(f[step]), num(f[0]), `${x}^${step}`, out).flatMap((v) => {
      if (!out.every && (has(v, '#i') || (step % 2 === 0 && evalf(v) < 0))) return [];
      const r = step % 2 || evalf(v) >= 0 ? power(v, num(1, step)) : mul(I, simplify(power(expand(neg(v)), HALF)));
      return step % 2 ? [r] : [neg(r), r];
    });
  }
  return asDecimals(f, out);
}

function asDecimals(f, out) {
  out.steps.push(['There is no short exact answer, so the solutions are found as decimals.', null]);
  for (const root of polyRoots(f)) {
    if (root[1] === 0) out.rounded.push(root[0]);
    else if (out.every) out.complex.push(root);
  }
  return [];
}

/** The three solutions of `x^3 = v`, or the four of `x^4 = v`. */
function allRoots(v, n, x, out) {
  const say = (text) => out.steps.push([text, null]);
  out.steps.push([`Get the ${n === 3 ? 'cube' : 'fourth power'} on its own.`, equation(power(sym(x), num(n)), num(v))]);
  const size = power(num(v.abs()), num(1, n));
  if (n === 3) {
    const r = v.sign > 0 ? size : neg(size);
    const side = mul(num(1, 2), power(num(3), HALF), I);
    const turns = [add(num(-1, 2), side), add(num(-1, 2), neg(side))];
    say(`One solution is the cube root. For the other two, multiply it by ${by(turns[0])} and ${by(turns[1])}, because the cube of both is 1.`);
    return [r, ...turns.map((t) => simplify(expand(mul(r, t))))];
  }
  if (v.sign > 0) {
    say('One solution is the fourth root. For the others, multiply it by i again and again, because i^4 is 1.');
    return [size, neg(size), mul(size, I), neg(mul(size, I))];
  }
  say('The fourth power of 1 + i is -4. So take the fourth root of a quarter of the size, times 1 + i, and multiply by i again and again.');
  const s = simplify(power(num(v.neg().div(new Q(4))), num(1, 4)));
  return [ONE, MINUS].flatMap((a) => [ONE, MINUS].map((b) => add(mul(a, s), mul(b, s, I))));
}

const ORDINALS = { 2: 'square', 3: 'cube', 4: 'fourth', 5: 'fifth', 6: 'sixth', 7: 'seventh', 8: 'eighth', 9: 'ninth' };
const ordinal = (n) => ORDINALS[n] || `${n}th`;

const FORMULA = [
  'div',
  ['pm', ['neg', ['sym', 'b']], ['call', 'sqrt', ['add', ['pow', ['sym', 'b'], ['num', '2']], ['neg', ['mul', ['num', '4'], ['sym', 'a'], ['sym', 'c']]]]]],
  ['mul', ['num', '2'], ['sym', 'a']],
];

/** `2(x - 3)^2 + 1 = 19`: with x in one square only, take the root instead of multiplying out. Null for anything else. */
function oneSquare(one, other, x, out) {
  const [left, right] = has(other, x) ? [other, one] : [one, other];
  if (has(right, x) || !isNum(right)) return null;
  const parts = termsOf(left);
  const inside = parts.filter((t) => has(t, x));
  if (inside.length !== 1 || parts.some((t) => !has(t, x) && !isNum(t))) return null;
  const [a, square] = splitCoef(inside[0]);
  const p = square.kind === '^' && square.args[1].key === '2' ? polyOf(square.args[0], x) : null;
  if (!p || p.length !== 2 || !p[0].sign) return null;
  const r = parts
    .filter(isNum)
    .reduce((v, t) => v.sub(t.q), right.q)
    .div(a);
  if (!r.sign && parts.length === 1) return null; // a product that is zero
  if (!a.is(1) || parts.length > 1) out.steps.push(['Get the square on its own.', equation(square, num(r))]);
  return rootSteps(p, r, x, out);
}

/** `(p1*x + p0)^2 = r`, from there to the solutions. */
function rootSteps(p, r, x, out) {
  if (r.sign < 0) {
    out.steps.push(['A square is never negative, so no real number works.', null]);
    return [];
  }
  const [q, k] = p;
  const base = polyExpr(p, x);
  if (!r.sign) {
    out.steps.push(['Only 0 has the square 0.', equation(base, ZERO)]);
    return [num(q.div(k).neg())];
  }
  const root = power(num(r), HALF);
  const put = (say, side, middle, away) => out.steps.push([say, ['rel', '=', treeOf(side), ['pm', treeOf(middle), treeOf(away)]]]);
  put('Take the square root of both sides. There are two: plus and minus.', base, ZERO, root);
  if (q.sign) {
    put(`${q.sign > 0 ? 'Subtract' : 'Add'} ${by(num(q.abs()))} ${q.sign > 0 ? 'from' : 'to'} both sides.`, mul(num(k), sym(x)), num(q.neg()), root);
  }
  if (!k.is(1)) put(`Divide both sides by ${by(num(k))}.`, sym(x), num(q.div(k).neg()), simplify(div(root, num(k.abs()))));
  const found = sortBy(
    [neg(root), root].map((s) => simplify(div(add(num(q.neg()), s), num(k)))),
    (e) => [evalf(e)],
  );
  if (isNum(root)) out.steps.push(['Work out both.', ['or', ...found.map((e) => equation(sym(x), e))]]);
  return found;
}

/** A quadratic equation, solved by completing the square. */
export function completeAndSolve(left, right, x) {
  const p = polyOf(expand(sub(left, right)), x);
  if (!p || p.length !== 3) throw new MathUnsolvedError('Completing the square needs a quadratic, such as x^2 + 6x + 5.');
  const out = new Solutions(x);
  const a = p[2];
  let now = `${left.key} = ${right.key}`;
  const put = (say, side, r) => {
    const next = `${side.key} = ${num(r).key}`;
    if (next === now) return;
    now = next;
    out.steps.push([say, equation(side, num(r))]);
  };
  put(`Bring everything with ${x} to the left and the plain number to the right.`, polyExpr([Q0, p[1], a], x), p[0].neg());
  const [c, b] = [p[0].div(a), p[1].div(a)];
  put(`Divide both sides by ${by(num(a))}.`, polyExpr([Q0, b, Q1], x), c.neg());
  const h = b.div(new Q(2));
  const [hh, r] = [h.mul(h), h.mul(h).sub(c)];
  if (h.sign) {
    put(`Half of ${by(num(b))} is ${by(num(h))}, and its square is ${by(num(hh))}. Add that to both sides.`, polyExpr([hh, b, Q1], x), r);
    put('Now the left side is a square.', power(polyExpr([h, Q1], x), num(2)), r);
  }
  out.exact = rootSteps([h, Q1], r, x, out);
  return out;
}

/** How `2x^2 + 12x + 5` becomes `2(x + 3)^2 - 13`. */
export function squareSteps([c, b, a], x) {
  const h = b.div(a.mul(new Q(2)));
  if (!h.sign) return [];
  const steps = [];
  const hh = treeOf(num(h.mul(h)));
  const tail = c.sign ? [treeOf(num(c))] : [];
  const start = [treeOf(power(sym(x), num(2))), treeOf(mul(num(b.div(a)), sym(x)))];
  const square = ['pow', treeOf(polyExpr([h, Q1], x)), ['num', '2']];
  const whole = (t) => {
    const inside = a.abs().is(1) ? t : ['mul', treeOf(num(a.abs())), t];
    return a.sign < 0 ? ['neg', inside] : inside;
  };
  const join = (t) => (tail.length ? ['add', t, ...tail] : t);
  if (!a.is(1)) steps.push([`Take out ${by(num(a))} from the terms with ${x}.`, join(whole(['add', ...start]))]);
  const inner = ['add', ...start, hh, ['neg', hh]];
  steps.push([
    `Half of ${by(num(b.div(a)))} is ${by(num(h))}, and its square is ${by(num(h.mul(h)))}. Add it and take it away again.`,
    a.is(1) ? [...inner, ...tail] : join(whole(inner)),
  ]);
  const gone = a.mul(h).mul(h);
  steps.push([
    `The first three terms are a square.${a.is(1) ? '' : ` The last one comes out, times ${by(num(a))}.`}`,
    ['add', whole(square), treeOf(num(gone.neg())), ...tail],
  ]);
  const k = c.sub(gone);
  if (tail.length) steps.push(['Put the numbers together.', k.sign ? ['add', whole(square), treeOf(num(k))] : whole(square)]);
  return steps;
}

function quadratic(a, b, c, x, out) {
  const d = expand(sub(mul(b, b), mul(num(4), a, c)));
  const [name, up] = x.split('^');
  const left = up ? ['pow', ['sym', name], ['num', up]] : ['sym', x];
  if (b.key === '0') {
    const r = simplify(div(neg(c), a));
    out.steps.push(['Get the square on its own.', ['rel', '=', ['pow', left, ['num', '2']], treeOf(r)]]);
    if (isNum(r) && r.q.sign < 0) {
      out.steps.push([out.every ? 'The root of a negative number has an i in it.' : 'A square is never negative, so no real number works.', null]);
    }
    if (!isNum(r) && !letters(r).length && evalf(r) < 0) {
      out.steps.push(['A square is never negative, so no real number works.', null]);
      return [];
    }
    const root = power(r, HALF);
    if (out.every || !has(root, '#i')) {
      out.steps.push(['Take the square root of both sides. There are two: plus and minus.', ['rel', '=', left, ['pm', PM_ZERO, treeOf(root)]]]);
    }
    return [neg(root), root];
  }
  out.steps.push(['Use the quadratic formula.', ['rel', '=', left, FORMULA]]);
  out.steps.push([`Here a = ${by(a)}, b = ${by(b)} and c = ${by(c)}, so b^2 - 4ac = ${by(d)}.`, null]);
  if (out.every && d.q.sign < 0) {
    out.steps.push([`That is negative, so its root has an i in it: ${by(power(d, HALF))}.`, null]);
  } else if (!letters(d).length && evalf(d) < 0) {
    out.steps.push(['That is negative, and a negative number has no real square root, so no real number works.', null]);
    if (!isNum(d)) return [];
  }
  const root = power(d, HALF);
  const two = mul(num(2), a);
  if ([a, b, c].every(isNum) && (out.every || d.q.sign >= 0)) {
    out.steps.push([
      'Put the numbers in.',
      ['rel', '=', left, ['div', ['pm', treeOf(neg(b)), d.q.sign < 0 ? treeOf(root) : ['call', 'sqrt', treeOf(d)]], treeOf(two)]],
    ]);
    const short = ['pm', treeOf(simplify(div(neg(b), two))), treeOf(simplify(div(root, num(two.q.abs()))))];
    if (!splitCoef(root)[0].is(1)) out.steps.push(['Divide both parts, and make the root as simple as you can.', ['rel', '=', left, short]]);
  }
  return [simplify(div(sub(neg(b), root), two)), simplify(div(add(neg(b), root), two))];
}

/** `8` is `2^3` and `1/9` is `3^-2`: the smallest base, and the power. */
function rootBase(b) {
  const root = (v, k) => (v < 1n << 1000n ? BigInt(Math.round(Number(v) ** (1 / k))) : 0n);
  for (let k = (b.n > b.d ? b.n : b.d).toString(2).length; k > 0; k -= 1) {
    const [p, q] = [root(b.n, k), root(b.d, k)];
    if (p ** BigInt(k) === b.n && q ** BigInt(k) === b.d) return p === 1n ? [new Q(q), -k] : [new Q(p, q), k];
  }
  return [b, 1];
}

/** `n` in `e = p^n`, or null. */
function powerOf(e, p) {
  if (e.kind === '^' && isNum(e.args[0])) {
    const n = powerOf(e.args[0], p);
    return n && expand(mul(n, e.args[1]));
  }
  if (e.kind === '*') {
    const found = e.args.map((t) => powerOf(t, p));
    return found.includes(null) ? null : expand(add(...found));
  }
  if (!isNum(e) || e.q.sign <= 0) return null;
  if (e.q.is(1)) return ZERO;
  const [b, k] = rootBase(e.q);
  if (b.cmp(p) === 0) return num(k);
  return rootBase(p)[0].cmp(p) === 0 && b.mul(p).is(1) ? num(-k) : null;
}

/** The exponents of both sides of `4^x = 8`, when both are powers of the same number, or null. */
function sameBase(left, right, x, out) {
  const t = [...walk(left), ...walk(right)].find((e) => e.kind === '^' && has(e.args[1], x) && isNum(e.args[0]));
  const q = t?.args[0].q;
  if (!q || q.sign <= 0 || q.is(1)) return null;
  const [p] = rootBase(q);
  const [a, b] = [powerOf(left, p), powerOf(right, p)];
  if (!a || !b) return null;
  const root = treeOf(num(p));
  out.steps.push([`Write both sides as powers of ${by(num(p))}.`, ['rel', '=', ['pow', root, treeOf(a)], ['pow', root, treeOf(b)]]]);
  out.steps.push(['The bases are the same, so the exponents are too.', equation(a, b)]);
  return [a, b];
}

/** Solve `f = v` by undoing one thing after another. Where `x` turns up in two places, the other methods go on. */
export function undo(f, v, x, out, depth) {
  const say = (text, tree = null) => out.steps.push([text, tree]);
  const both = (a, values) => values.flatMap((w) => undo(a, w, x, out, depth + 1));
  for (let round = 0; round < 40; round += 1) {
    if (f.key === x) return [simplify(v)];
    if (f.kind === '+' || f.kind === '*') {
      if (f.args.filter((t) => has(t, x)).length > 1) return solveZero(expand(sub(f, v)), x, out, depth + 1);
      const sum = f.kind === '+';
      const others = f.args.filter((t) => !has(t, x));
      const rest = sum ? add(...others) : mul(...others);
      f = f.args.find((t) => has(t, x));
      if (sum) {
        v = expand(sub(v, rest));
        const plus = splitCoef(rest)[0].sign > 0;
        const words = `${plus ? 'Subtract' : 'Add'} ${by(plus ? rest : neg(rest))} ${plus ? 'from' : 'to'} both sides.`;
        say(rest.kind === '+' ? 'Move the rest to the other side.' : words, equation(f, v));
      } else {
        v = simplify(div(v, rest));
        say(`Divide both sides by ${by(rest)}.`, equation(f, v));
      }
      continue;
    }
    const real = !letters(v).length;
    if (f.kind === '^' && !has(f.args[1], x)) {
      const [b, e] = f.args;
      if (!isNum(e)) {
        f = b;
        v = power(v, power(e, MINUS));
        say('Undo the power.', equation(f, v));
        continue;
      }
      const { q } = e;
      if (v.key === '0' && q.sign < 0) return [];
      const nth = ordinal(Number(absBig(q.n)));
      if (q.n % 2n === 0n) {
        if (real && evalf(v) < 0) {
          say('An even power is never negative, so no real number works.');
          return [];
        }
        const r = power(v, num(Q1.div(q)));
        const words = q.isInt ? `Take the ${nth} root of both sides. There are two: plus and minus.` : 'Undo the power.';
        say(words, ['rel', '=', treeOf(b), ['pm', PM_ZERO, treeOf(r)]]);
        return both(b, r.key === '0' ? [r] : [neg(r), r]);
      }
      if (q.d % 2n === 0n && real && evalf(v) < 0) {
        say(`${q.d === 2n ? 'A square root' : 'An even root'} is never negative, so no real number works.`);
        return [];
      }
      f = b;
      v = expand(power(v, num(Q1.div(q))));
      let root = q.isInt ? `Take the ${nth} root of both sides.` : 'Undo the power.';
      if (q.isInt && q.n === -1n) root = 'Turn both sides upside down.';
      say(q.n === 1n ? `Raise both sides to the power ${by(num(Q1.div(q)))}.` : root, equation(f, v));
    } else if (f.kind === '^') {
      const [b, e] = f.args;
      if (has(b, x)) throw unsolved();
      if (real && evalf(v) <= 0) {
        say('A power of a positive number is never zero or negative, so no real number works.');
        return [];
      }
      const same = sameBase(f, v, x, out);
      if (same) {
        [f, v] = same;
        if (!polyOf(f, x)) continue;
        const inner = solve(f, v, x);
        out.steps.push(...inner.steps);
        out.rounded.push(...inner.rounded);
        return inner.exact;
      }
      f = e;
      v = b.key === '#e' ? fn('ln', v) : fn('log', v, b);
      say('Take the logarithm of both sides.', equation(f, v));
    } else {
      const { name } = f;
      const [a, base] = f.args;
      if (name === 'ln') {
        f = a;
        v = power(E, v);
        say('Raise e to both sides.', equation(f, v));
      } else if (name === 'log' && !has(base, x)) {
        f = a;
        v = power(base, v);
        say('Raise the base to both sides.', equation(f, v));
      } else if (name === 'abs') {
        if (real && evalf(v) < 0) {
          say('An absolute value is never negative, so no real number works.');
          return [];
        }
        const nil = v.key === '0';
        say('What is inside is either the number or its opposite.', nil ? equation(a, v) : ['or', equation(a, v), equation(a, neg(v))]);
        return both(a, nil ? [v] : [neg(v), v]);
      } else if (['asin', 'acos', 'atan'].includes(name)) {
        f = a;
        v = fn(name.slice(1), v);
        say(`Take the ${name.slice(1)} of both sides.`, equation(f, v));
      } else if (['sin', 'cos', 'tan'].includes(name) && real) {
        if (name !== 'tan' && Math.abs(evalf(v)) > 1) {
          say(`${name} is never outside -1 to 1, so no real number works.`);
          return [];
        }
        out.periodic = true;
        const start = fn(`a${name}`, v);
        const turn = mul(num(name === 'tan' || v.key === '0' ? 1 : 2), PI, sym('n'));
        const single = name === 'tan' || ['0', '1', '-1'].includes(v.key);
        const values = (single ? [start] : [start, name === 'sin' ? sub(PI, start) : neg(start)]).map((w) => add(w, turn));
        const lines = values.map((w) => equation(a, w));
        say(`${name} repeats, so n can be any whole number.`, lines.length > 1 ? ['or', ...lines] : lines[0]);
        return both(a, values);
      } else throw unsolved();
    }
  }
  throw new MathUnsolvedError('SparkQuill has no exact method for this equation.');
}

/** The ranges where `left op right` holds. */
/** Where `holds` is true: [low, high, low counts, high counts]. It can only change at `points`, [place, counts itself]. */
function rangesOf(points, holds) {
  const out = [];
  const ends = points.map((m) => evalf(m[0]));
  const tests = ends.length ? [ends[0] - 1, ...ends.slice(1).map((b, i) => (ends[i] + b) / 2), ends.at(-1) + 1] : [0.7310585786];
  tests.forEach((t, k) => {
    const low = k ? points[k - 1] : [NEG_INF, false];
    const high = points[k] || [INF, false];
    if (holds(t)) {
      const last = out.at(-1);
      if (last && last[1].key === low[0].key && (last[3] || low[1])) out[out.length - 1] = [last[0], high[0], last[2], high[1]];
      else out.push([low[0], high[0], low[1], high[1]]);
    } else if (high[1] && points[k] && !holds(tests[k + 1])) out.push([high[0], high[0], true, true]);
  });
  return out;
}

export function solveInequality(left, right, op, wanted = null, ends = null) {
  const f = sub(left, right);
  const names = letters(f);
  const x = !wanted && names.includes('x') && names.includes('y') ? 'y' : pickLetter(f, wanted);
  if (names.some((n) => n !== x)) return alone(left, right, op, x);
  const out = new Solutions(x, []);
  const closed = op === '<=' || op === '>=';
  const isSame = isZero(expand(f));
  if (isSame && closed) {
    alwaysEqual(left, right, x, out);
    if (!out.ranges.length) out.ranges = [[NEG_INF, INF, false, false]];
    return out;
  }
  const run = [left, right].map((side) => compileReal(side));
  const holds = (v) => {
    let y;
    try {
      y = run[0]({ [x]: v }) - run[1]({ [x]: v });
    } catch (err) {
      onlyThese(err, MathDomainError);
      return false;
    }
    if (Number.isNaN(y) || isSame) return false;
    if (op[0] === '<') return y < 0;
    return op[0] === '>' ? y > 0 : y !== 0;
  };
  const lines = linearSteps(left, right, x, op);
  if (lines) out.steps = lines;
  const marks = new Map();
  if (has(expand(f), x)) {
    const inner = solve(left, right, x);
    if (trig.hasAngles(f)) return repeating([left, right], op, x, inner, ends, holds);
    for (const e of [...inner.exact, ...inner.rounded.map((v) => num(Q.parse(decimal(v))))]) marks.set(e.key, [e, closed]);
    if (!lines && marks.size) {
      out.steps.push(...inner.steps, ['The two sides are equal there. Between those points, one side stays larger, so test one number in each part.', null]);
    }
  }
  // points where f stops being defined count as borders too
  for (const [e, may] of borders([left, right], x)) {
    if (!marks.has(e.key)) marks.set(e.key, [e, may && holds(evalf(e)) && hasValueAt(left, right, x, e)]);
  }
  out.ranges = rangesOf(
    sortBy([...marks.values()], (m) => evalf(m[0])),
    holds,
  );
  const [only] = out.ranges;
  if (out.ranges.length === 1 && only[0].key === NEG_INF.key && only[1].key === '#inf') out.everything = true;
  return out;
}

/** An inequality with sines, cosines or tangents. */
function repeating([left, right], op, x, inner, ends, holds) {
  const out = new Solutions(x, []);
  const turn = trig.periodOf(sub(left, right), x);
  if (!turn || inner.rounded.length || inner.everything || inner.ranges) {
    throw new MathUnsolvedError("SparkQuill can't solve this inequality.", { hint: 'Draw it to see where it holds.' });
  }
  const [low, high, lowIn, highIn] = ends || [ZERO, turn, true, false];
  const marks = new Map(trig.inRange(inner.exact, low, high, true, true).map((e) => [e.key, [e, op === '<=' || op === '>=']]));
  for (const [e, may] of borders([left, right], x)) {
    for (const v of trig.inRange([e], low, high, true, true)) {
      if (!marks.has(v.key)) marks.set(v.key, [v, may && holds(evalf(v)) && hasValueAt(left, right, x, v)]);
    }
  }
  if (inner.exact.length) {
    out.steps.push(...inner.steps, ['The two sides are equal there. Between those points, one side stays larger, so test one number in each part.', null]);
  }
  const inOrder1 = () => sortBy([...marks.values()], (m) => evalf(m[0]));
  if (ends) {
    // prettier-ignore
    for (const [e, may] of [[low, lowIn], [high, highIn]]) marks.set(e.key, [e, may && (marks.get(e.key)?.[1] ?? holds(evalf(e)))]);
    const [a, b] = [evalf(low), evalf(high)];
    out.ranges = rangesOf(inOrder1(), (v) => a < v && v < b && holds(v));
    return out;
  }
  marks.delete(turn.key);
  if (marks.size) out.ranges = forever(inOrder1(), turn, holds);
  else if (holds(0.7310585786)) out.ranges = [[NEG_INF, INF, false, false]];
  out.everything = out.ranges.length === 1 && out.ranges[0][0].key === NEG_INF.key;
  out.periodic = out.ranges.length > 0 && !out.everything;
  return out;
}

/** The ranges of one period, with `+ 2pi*n` at both ends. */
function forever(marks, turn, holds) {
  const [first, may] = marks[0];
  const end = simplify(add(first, turn));
  const [a, b] = [evalf(first), evalf(end)];
  let found = rangesOf([...marks, [end, may]], (v) => a < v && v < b && holds(v));
  const last = found.at(-1);
  const meets = found.length > 0 && found[0][0].key === first.key && last[1].key === end.key && may;
  if (meets && found.length === 1) return [[NEG_INF, INF, false, false]];
  // one range runs over the end
  if (meets) found = [...found.slice(1, -1), [last[0], simplify(add(found[0][1], turn)), last[2], found[0][3]]];
  else if (found.length > 1 && last[0].key === last[1].key && last[0].key === end.key) found.pop();
  const more = mul(turn, sym('n'));
  const near = found.map(([low, high, ...ends]) => {
    const back = evalf(high) > evalf(turn) * (1 + 1e-9);
    return [...[low, high].map((e) => (back ? simplify(sub(e, turn)) : e)), ...ends];
  });
  return sortBy(near, (r) => evalf(r[0])).map(([low, high, ...ends]) => [add(low, more), add(high, more), ...ends]);
}

/** The solutions of an equation from `low` to `high`. */
export function between(s, low, high, lowIn, highIn) {
  const x = s.letter;
  const out = new Solutions(x);
  out.steps = s.steps;
  if (s.everything || s.ranges) {
    out.ranges = shareRanges(s.everything ? [[NEG_INF, INF, false, false]] : s.ranges, [[low, high, lowIn, highIn]]);
    return out;
  }
  out.exact = trig.inRange(s.exact, low, high, lowIn, highIn);
  out.rounded = s.rounded.filter((v) => evalf(low) < v && v < evalf(high));
  if (s.periodic) out.steps.push([`Put in whole numbers for n, and keep what is in the range for ${x}.`, out.tree()]);
  return out;
}

/** An inequality with several letters, with `x` on its own. */
function alone(left, right, sign, x) {
  const cs = coefficients(expand(sub(left, right)), x);
  if (!cs || cs.length !== 2 || !isNum(cs[1])) {
    throw new MathUnsolvedError(`SparkQuill can only get ${x} on its own here when it has a plain number in front.`);
  }
  const out = new Solutions(x);
  const c = cs[1].q;
  let rest = expand(neg(cs[0]));
  let op = sign;
  if (has(right, x) || left.key !== mul(cs[1], sym(x)).key) {
    out.steps.push([`Bring the terms with ${x} to one side and the rest to the other.`, equation(mul(cs[1], sym(x)), rest, op)]);
  }
  if (!c.is(1)) {
    rest = expand(mul(num(Q1.div(c)), rest));
    const isTurned = c.sign < 0 && Object.hasOwn(FLIP, op);
    if (isTurned) op = FLIP[op];
    out.steps.push([`Divide both sides by ${by(cs[1])}.${isTurned ? ' A negative number turns the sign around.' : ''}`, equation(sym(x), rest, op)]);
  }
  out.side = [op, rest];
  return out;
}

/** What solves all of the parts (`and`) or at least one of them (`or`). */
export function combine(kind, parts, x) {
  const sets = parts.map((p) => {
    if (p.periodic || p.rounded.length) throw new MathUnsolvedError("SparkQuill can't join these parts exactly.", { hint: 'Solve each part on its own.' });
    if (p.everything) return [[NEG_INF, INF, false, false]];
    return p.ranges || p.exact.map((e) => [e, e, true, true]);
  });
  const out = new Solutions(x, mergeRanges(kind === 'and' ? sets.reduce(shareRanges) : sets.flat()));
  const [only] = out.ranges;
  out.everything = out.ranges.length === 1 && only[0].key === NEG_INF.key && only[1].key === '#inf';
  return out;
}

/** Where a part of the sides stops having a value, and whether it may still have one right there. */
export function borders(sides, x) {
  const out = new Map();
  for (const t of sides.flatMap((side) => [...walk(side)])) {
    const [a, n] = t.args;
    if (t.kind === 'f' && t.name === 'tan' && has(a, x)) {
      for (const e of solve(fn('cos', a), ZERO, x).exact) out.set(e.key, [e, false]);
      continue;
    }
    const power1 = t.kind === '^' && isNum(n) && has(a, x) && (n.q.sign < 0 || n.q.d % 2n === 0n);
    if (!power1 && !(t.kind === 'f' && (t.name === 'ln' || t.name === 'log') && has(a, x))) continue;
    const found = solve(a, ZERO, x);
    const may = t.kind === '^' && n.q.sign > 0;
    for (const e of [...found.exact, ...found.rounded.map((v) => num(Q.parse(decimal(v))))]) out.set(e.key, [e, may && (out.get(e.key)?.[1] ?? true)]);
  }
  return [...out.values()];
}

const swap = (list, k, v) => list.map((x, i) => (i === k ? v : x));

/** Two equations that lose a letter, or all their squares, when a multiple of one is taken away from the other. */
function withoutLetter(fs, names) {
  let found = null;
  for (const [i, f] of fs.entries()) {
    for (const [j, g] of fs.entries()) {
      for (const n of i === j ? [] : names) {
        const [a, b] = [coefficients(f, n), coefficients(g, n)];
        if (!a || a.length !== b?.length || a.length < 2 || !isNum(a.at(-1)) || !isNum(b.at(-1))) continue;
        const left = expand(sub(f, mul(div(a.at(-1), b.at(-1)), g)));
        if (!has(left, n)) return [i, j, n, left];
        const parts = names.map((m) => coefficients(left, m));
        if (!found && parts.every((p) => p && p.length <= 2 && (p.length < 2 || isNum(p[1])))) found = [i, j, '', left];
      }
    }
  }
  return found;
}

/** An equation that's a product: it's 0 if one of these parts is 0. A power such as e^x never is. */
function inParts(fs, names) {
  const inside = (e) => names.some((n) => has(e, n));
  for (const [i, f] of fs.entries()) {
    const whole = factor(f);
    const parts = new Map();
    let simpler = false;
    for (const p of (whole.kind === '*' ? whole.args : [whole]).filter(inside)) {
      let part = p;
      if (p.kind === '^') {
        simpler = true;
        if (!inside(p.args[0]) || (isNum(p.args[1]) && p.args[1].q.sign < 0)) continue;
        [part] = p.args;
      }
      parts.set(part.key, part);
    }
    if (simpler || parts.size > 1) return [i, [...parts.values()]];
  }
  return null;
}

/** An equation such as xy = 12: neither letter can be 0, so x = 12/y. */
function overLetter(fs, names) {
  for (const [i, f] of fs.entries()) {
    for (const n of names) {
      const cs = coefficients(f, n);
      if (cs?.length === 2 && isNum(cs[0]) && !isZero(cs[0])) return { i, n, values: [simplify(div(neg(cs[0]), cs[1]))] };
    }
  }
  return null;
}

/** Values for several letters: [answers, steps, free letters]. `equations` are [left, right] pairs. */
export function solveSystem(equations, wanted = null) {
  const start = equations.map(([a, b]) => expand(sub(a, b)));
  const names = wanted || [...new Set(start.flatMap(letters))].sort();
  if (names.length > 8 || start.length > 12) throw new MathLimitError('That is too many letters or equations.');
  const steps = [];
  let cases = 0;

  const easiest = (fs) => {
    // a letter to get on its own: first degree, with a plain number in front if possible
    let best = null;
    fs.forEach((f, i) =>
      names.forEach((n, k) => {
        if (!has(f, n)) return;
        const cs = coefficients(f, n);
        if (!cs || cs.length !== 2) return;
        const c = cs[1];
        if (!isNum(c) && names.some((m) => has(c, m))) return;
        const cost = [!isNum(c), !(isNum(c) && c.q.abs().is(1)), i, k];
        if (!best || sortBy([best.cost, cost], (v) => v)[0] === cost) best = { cost, i, n, values: [expand(div(neg(cs[0]), c))] };
      }),
    );
    if (best) return best;
    for (const [i, f] of fs.entries()) {
      const inside = names.filter((n) => has(f, n));
      if (inside.length !== 1) continue;
      const s = solve(f, ZERO, inside[0]);
      return s.periodic || s.rounded.length ? null : { i, n: inside[0], values: s.exact };
    }
    return null;
  };

  const go = (all, known, depth) => {
    const fs = all.filter((f) => !isZero(f));
    if (fs.some((f) => !names.some((n) => has(f, n)))) return [];
    if (!fs.length) return [known];
    let best = easiest(fs);
    const split = !best && depth <= 12 && cases < 60 ? inParts(fs, names) : null;
    if (split) {
      const [i, parts] = split;
      return parts.flatMap((p, k) => {
        cases += 1;
        const product = `Equation ${i + 1} is a product, so one of its parts is 0. ${k ? 'Another' : 'One'} case:`;
        steps.push([parts.length > 1 ? product : `Equation ${i + 1} is only 0 if this part is 0.`, equation(p, ZERO)]);
        return go(swap(fs, i, p), known, depth + 1);
      });
    }
    const better = !best && depth <= 12 ? withoutLetter(fs, names) : null;
    if (better) {
      const [i, j, n, f] = better;
      steps.push([`Take a multiple of equation ${j + 1} away from equation ${i + 1}, so that ${n ? `${n} is` : 'the squares are'} gone.`, equation(f, ZERO)]);
      return go(swap(fs, i, f), known, depth + 1);
    }
    if (!best && depth <= 12) best = overLetter(fs, names);
    if (!best || depth > 12) throw new MathUnsolvedError('SparkQuill has no exact method for this system.');
    const { i, n, values } = best;
    const others = fs.filter((_, k) => k !== i);
    return values.flatMap((v) => {
      steps.push([fs.length > 1 ? `Equation ${i + 1} gives ${n}.` : `The last equation gives ${n}.`, equation(sym(n), v)]);
      const rest = others.map((f) => simplify(expand(subs(f, { [n]: v }))));
      if (rest.some((e) => has(e, '#inf')) || Object.values(known).some((e) => has(subs(e, { [n]: v }), '#inf'))) {
        steps.push(["That would divide by 0, so it's no solution.", null]);
        return [];
      }
      if (rest.length && others.some((f) => has(f, n))) {
        const lines = rest.map((f) => equation(f, ZERO));
        steps.push([`Put that in place of ${n} in the rest.`, lines.length > 1 ? ['seq', ...lines] : lines[0]]);
      }
      const changed = Object.fromEntries(Object.entries(known).map(([k, e]) => [k, expand(subs(e, { [n]: v }))]));
      return go(rest, { ...changed, [n]: v }, depth + 1);
    });
  };

  const found = go(start, {}, 0);
  const keyOf = (a) => sortBy(Object.keys(a), (k) => k).map((k) => `${k} = ${a[k].key}`).join(); // prettier-ignore
  const answers = [...new Map(found.map((a) => [keyOf(a), a])).values()];
  const free = names.filter((n) => answers.some((a) => !Object.hasOwn(a, n)));
  if (!answers.length) steps.push(['What is left is never true, so there is no solution.', null]);
  return [answers, steps, free];
}

export { Expr };
