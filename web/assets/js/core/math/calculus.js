/**
 * Derivatives, integrals, limits, series and numeric methods. Mirrors
 * src/sparkquill/mathkit/calculus.py.
 */
import { MathConvergenceError, MathDomainError, MathLimitError, MathUnsolvedError } from '../errors.js';
import { Q, sortBy } from './rational.js';
// prettier-ignore
import { NEG_INF, asFraction, coefficients, factorPoly, onlyThese, polyDiff, polyDiv, polyExpr, polyMul, polyOf, simplify, solve,
  together } from './algebra.js';
// prettier-ignore
import { E, HALF, INF, MINUS, ONE, TWO, ZERO, add, compileReal, div, evalf, expand, fn, has, isInt, isNum, isZero, letters, mul, neg, num, power,
  sameValue, splitCoef, sub, subs, sym, walk } from './expr.js';

const Q0 = new Q(0);
const Q1 = new Q(1);
const attempt = (make, ...classes) => {
  try {
    return make();
  } catch (err) {
    onlyThese(err, ...classes);
    return null;
  }
};

/** The derivative with respect to `x`. */
export function diff(e, x) {
  if (!has(e, x)) return ZERO;
  if (e.kind === 's') return ONE;
  if (e.kind === '+') return add(...e.args.map((a) => diff(a, x)));
  if (e.kind === '*') return add(...e.args.map((f, i) => mul(...e.args.filter((_, j) => j !== i), diff(f, x))));
  if (e.kind === '^') {
    const [b, p] = e.args;
    if (!has(p, x)) return mul(p, power(b, add(p, MINUS)), diff(b, x));
    if (!has(b, x)) return mul(e, fn('ln', b), diff(p, x));
    return mul(e, add(mul(diff(p, x), fn('ln', b)), mul(p, diff(b, x), power(b, MINUS))));
  }
  const [a, base] = e.args;
  const d = diff(a, x);
  if (e.name === 'log') return has(base, x) ? diff(div(fn('ln', a), fn('ln', base)), x) : div(d, mul(a, fn('ln', base)));
  return mul(outer(e, a), d);
}

function outer(e, a) {
  const square = () => power(a, TWO);
  switch (e.name) {
    case 'sin':
      return fn('cos', a);
    case 'cos':
      return neg(fn('sin', a));
    case 'tan':
      return power(fn('cos', a), num(-2));
    case 'asin':
      return power(sub(ONE, square()), num(-1, 2));
    case 'acos':
      return neg(power(sub(ONE, square()), num(-1, 2)));
    case 'atan':
      return power(add(ONE, square()), MINUS);
    case 'ln':
      return power(a, MINUS);
    case 'sinh':
      return fn('cosh', a);
    case 'cosh':
      return fn('sinh', a);
    case 'tanh':
      return power(fn('cosh', a), num(-2));
    case 'asinh':
      return power(add(square(), ONE), num(-1, 2));
    case 'acosh':
      return power(add(square(), MINUS), num(-1, 2));
    case 'atanh':
      return power(sub(ONE, square()), MINUS);
    case 'abs':
      return div(a, e);
    default:
      throw new MathUnsolvedError(`SparkQuill has no derivative for ${e.name}.`);
  }
}

// --- integrals --------------------------------------------------------------

/** An antiderivative, without the `+ C`. It is checked by taking its derivative. */
export function integrate(e, x) {
  let out = integral(e, x, 0);
  if (out) {
    out = simplify(out);
    if (sameValue(diff(out, x), e)) return out;
  }
  throw new MathUnsolvedError("SparkQuill can't find this integral in exact form.", { hint: 'With two limits, nint gives it as a decimal.' });
}

/** `a` when `e` is `a*x + b`. */
function linear(e, x) {
  const cs = coefficients(e, x);
  return cs && cs.length === 2 ? cs[1] : null;
}

const lnAbs = (v) => fn('ln', fn('abs', v));

/** A power of `a*x + b`, of a wave or of a quadratic. */
function powerRule(e, x) {
  const [b, p] = e.args;
  if (has(p, x)) {
    const a = linear(p, x);
    return a && !has(b, x) ? div(e, mul(a, fn('ln', b))) : null;
  }
  let a = linear(b, x);
  if (a) {
    if (p.key === '-1') return div(lnAbs(b), a);
    const up = add(p, ONE);
    return div(power(b, up), mul(a, up));
  }
  if (b.kind === 'f' && (b.name === 'sin' || b.name === 'cos')) {
    const [u] = b.args;
    const sine = b.name === 'sin';
    a = linear(u, x);
    if (a && p.key === '-2') return div(sine ? neg(power(fn('tan', u), MINUS)) : fn('tan', u), a);
    if (a && p.key === '-1') {
      const [s, c] = [fn('sin', u), fn('cos', u)];
      return div(lnAbs(sine ? div(sub(ONE, c), s) : div(add(ONE, s), c)), a);
    }
    if (a && p.key === '2') {
      const wave = div(fn('sin', mul(TWO, u)), mul(num(4), a));
      return add(div(sym(x), TWO), sine ? neg(wave) : wave);
    }
    if (isInt(p) && p.q.n > 2n && p.q.n <= 12n) {
      const { n } = p.q;
      if (n % 2n) {
        // one stays to undo the chain rule, the rest becomes the other one
        const other = fn(sine ? 'cos' : 'sin', u);
        return integral(expand(mul(b, power(sub(ONE, power(other, TWO)), num(n / 2n)))), x, 1);
      }
      const wave = fn('cos', mul(TWO, u));
      return integral(expand(power(div(add(ONE, sine ? neg(wave) : wave), TWO), num(n / 2n))), x, 1);
    }
  }
  const cs = polyOf(b, x);
  if (cs && cs.length === 3 && p.key === '-1/2' && !cs[1].sign) {
    const r = num(cs[2].abs());
    if (cs[2].sign < 0 && cs[0].sign > 0) return div(fn('asin', mul(sym(x), power(div(r, num(cs[0])), HALF))), power(r, HALF));
    if (cs[2].sign > 0) return div(lnAbs(add(mul(power(r, HALF), sym(x)), power(b, HALF))), power(r, HALF));
  }
  return null;
}

function functionRule(e, u) {
  const under = () => power(sub(ONE, power(u, TWO)), HALF);
  const logs = () => sub(mul(u, fn('ln', u)), u);
  switch (e.name) {
    case 'sin':
      return neg(fn('cos', u));
    case 'cos':
      return fn('sin', u);
    case 'tan':
      return neg(lnAbs(fn('cos', u)));
    case 'ln':
      return logs();
    case 'log':
      return div(logs(), fn('ln', e.args[1]));
    case 'sinh':
      return fn('cosh', u);
    case 'cosh':
      return fn('sinh', u);
    case 'tanh':
      return fn('ln', fn('cosh', u));
    case 'asin':
      return add(mul(u, e), under());
    case 'acos':
      return sub(mul(u, e), under());
    case 'atan':
      return sub(mul(u, e), mul(HALF, fn('ln', add(ONE, power(u, TWO)))));
    case 'abs':
      return div(mul(u, e), TWO);
    default:
      return null;
  }
}

/** One function of `a*x + b`. */
function table(e, x) {
  if (e.kind === '^') return powerRule(e, x);
  if (e.kind !== 'f') return null;
  const [u] = e.args;
  const a = linear(u, x);
  if (!a || (e.name === 'log' && has(e.args[1], x))) return null;
  const made = functionRule(e, u);
  return made && div(made, a);
}

function integral(e, x, depth) {
  if (depth > 6) return null;
  if (!has(e, x)) return mul(e, sym(x));
  if (e.key === x) return div(power(e, TWO), TWO);
  if (e.kind === '+') {
    const out = e.args.map((t) => integral(t, x, depth));
    return out.every(Boolean) ? add(...out) : null;
  }
  const fixed = e.kind === '*' ? e.args.filter((f) => !has(f, x)) : [];
  if (fixed.length) {
    const inner = integral(mul(...e.args.filter((f) => has(f, x))), x, depth);
    return inner && mul(...fixed, inner);
  }
  const known = table(e, x) || rational(e, x) || substitute(e, x, depth) || (e.kind === '*' && byParts(e, x, depth));
  if (known) return known;
  const flat = expand(e);
  return flat.kind === '+' ? integral(flat, x, depth + 1) : null;
}

/** u for an inner piece whose derivative is there too. */
function substitute(e, x, depth) {
  const pieces = new Map();
  for (const t of walk(e)) {
    if (has(t, x) && t.key !== x && t.key !== e.key) pieces.set(t.key, t);
    if (t.kind === 'f' || t.kind === '^') for (const a of t.args) if (has(a, x) && a.key !== x) pieces.set(a.key, a);
  }
  const u = sym('_u');
  for (const t of sortBy([...pieces.values()], (v) => [v.key.length, v.key])) {
    const rest = attempt(
      () => {
        const d = diff(t, x);
        if (d.key === '0') return null;
        const out = subs(simplify(div(e, d)), { [t.key]: u });
        if (t.kind === '^' && isNum(t.args[1])) return null;
        const lead = t.args.at(-1);
        return has(out, x) && t.kind === '+' && lead.key === x ? expand(subs(out, { [x]: sub(u, sub(t, lead)) })) : out;
      },
      MathUnsolvedError,
      MathDomainError,
      MathLimitError,
    );
    if (rest && ((!has(rest, x) && has(rest, '_u')) || !letters(rest).length)) {
      const inner = integral(rest, '_u', depth + 1);
      if (inner) return subs(inner, { _u: t });
    }
  }
  return null;
}

/** A polynomial, or a logarithm, times something with a known integral. */
function byParts(e, x, depth) {
  for (const first of ['ln', 'log', 'asin', 'acos', 'atan', 'poly']) {
    for (const f of e.args) {
      if (first === 'poly' ? !coefficients(f, x) : !(f.kind === 'f' && f.name === first)) continue;
      const g = integral(mul(...e.args.filter((o) => o !== f)), x, depth + 1);
      if (!g || g.key === e.key) continue;
      const left = integral(expand(mul(g, diff(f, x))), x, depth + 1);
      if (left) return sub(mul(f, g), left);
    }
  }
  const waves = e.args.filter((f) => f.kind === 'f' && (f.name === 'sin' || f.name === 'cos'));
  const rest = mul(...e.args.filter((f) => !waves.includes(f)));
  if (waves.length === 1 && rest.kind === '^' && !has(rest.args[0], x)) {
    // e^(ax) times a wave
    const [u] = waves[0].args;
    const a = linear(mul(rest.args[1], fn('ln', rest.args[0])), x);
    const b = linear(u, x);
    if (a && b) {
      const [s, c] = [fn('sin', u), fn('cos', u)];
      const top = waves[0].name === 'sin' ? sub(mul(a, s), mul(b, c)) : add(mul(a, c), mul(b, s));
      return div(mul(rest, top), add(mul(a, a), mul(b, b)));
    }
  }
  return null;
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
  if (a.length === 1 && !a[0].sign) return add(...out);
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
  const found = rows.map((row) => row.at(-1));
  const two = new Q(2);
  made.forEach(([f, j, up], i) => {
    if (up) return;
    const fx = polyExpr(f, x);
    if (f.length === 2) {
      const v = num(found[i].div(f[1]));
      out.push(j === 1 ? mul(v, lnAbs(fx)) : mul(v, num(1, 1 - j), power(fx, num(1 - j))));
      return;
    }
    const [q, p] = [found[i], found[i + 1]];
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
  return add(...out);
}

/** The exact integral from `a` to `b` and the antiderivative used, checked against a numeric one. */
export function definite(e, x, a, b) {
  const f = integrate(e, x);
  const end = (p, side) => {
    const value = has(p, '#inf') ? null : attempt(() => subs(f, { [x]: p }), MathDomainError);
    return value || limit(f, x, p, side); // an open end, such as ln(x) at 0
  };
  const ends = [end(a, 1), end(b, -1)];
  if (ends.some((v) => has(v, '#inf'))) throw new MathDomainError('This integral does not settle on a value: it grows without end.');
  const out = simplify(sub(ends[1], ends[0]));
  // a polynomial has a value everywhere
  if (![out, a, b].some((v) => letters(v).length) && !coefficients(e, x)) {
    const guess = attempt(() => quad(compileReal(e), x, evalf(a), evalf(b)), MathDomainError, MathConvergenceError);
    if (guess === null || Math.abs(guess - evalf(out)) > 1e-4 * Math.max(1, Math.abs(guess))) {
      throw new MathDomainError('The function has no value somewhere between the limits, so this integral does not exist.');
    }
  }
  return [out, f];
}

/** The area under a curve as a decimal: Simpson's rule, with smaller steps where the curve bends. */
export function quad(run, x, a, b) {
  if (a === b) return 0;
  if (a > b) return -quad(run, x, b, a);
  if (a === -Infinity || b === Infinity) {
    // squeeze the endless part into 0 to 1
    const bent = (env) => {
      const t = env[x];
      if (t <= 0 || t >= 1) return 0;
      if (a === -Infinity && b === Infinity) {
        const s = 2 * t - 1;
        if (Math.abs(s) >= 1) return 0;
        return ((run({ [x]: s / (1 - s * s) }) * (1 + s * s)) / (1 - s * s) ** 2) * 2;
      }
      return run({ [x]: b === Infinity ? a + t / (1 - t) : b - t / (1 - t) }) / (1 - t) ** 2;
    };
    return quad(bent, x, 0, 1);
  }
  let budget = 40000;
  const f = (v) => {
    budget -= 1;
    if (budget < 0) throw new MathConvergenceError('The area does not settle on a value.');
    let y;
    try {
      y = run({ [x]: v });
    } catch (err) {
      if (!(err instanceof MathDomainError) || (v !== a && v !== b)) throw err;
      y = run({ [x]: v + (b - a) * (v === a ? 1e-12 : -1e-12) }); // an open end, such as 1/sqrt(x) at 0
    }
    if (!Number.isFinite(y)) throw new MathDomainError('The function has no value there.');
    return y;
  };
  const part = (lo, hi, fl, fm, fh, whole, eps, depth) => {
    const mid = (lo + hi) / 2;
    const fa = f((lo + mid) / 2);
    const fb = f((mid + hi) / 2);
    const left = ((mid - lo) / 6) * (fl + 4 * fa + fm);
    const right = ((hi - mid) / 6) * (fm + 4 * fb + fh);
    const gap = left + right - whole;
    // a large area can't be closer than its own figures
    if (Math.abs(gap) <= Math.max(15 * eps, 1e-12 * (Math.abs(left) + Math.abs(right))) || depth <= 0) {
      if (depth <= 0 && Math.abs(gap) > 1e-6 * Math.max(1, Math.abs(whole))) throw new MathConvergenceError('The area does not settle on a value.');
      return left + right + gap / 15;
    }
    return part(lo, mid, fl, fa, fm, left, eps / 2, depth - 1) + part(mid, hi, fm, fb, fh, right, eps / 2, depth - 1);
  };
  const parts = [];
  const n = 16;
  for (let k = 0; k < n; k += 1) {
    const lo = a + ((b - a) * k) / n;
    const hi = a + ((b - a) * (k + 1)) / n;
    const [fl, fm, fh] = [f(lo), f((lo + hi) / 2), f(hi)];
    parts.push([lo, hi, fl, fm, fh, ((hi - lo) / 6) * (fl + 4 * fm + fh)]);
  }
  // the ends may be open, and say nothing about the size
  const eps = Math.max(1e-11, 1e-13 * parts.slice(1, -1).reduce((sum, p) => sum + Math.abs(p[5]), 0));
  return parts.reduce((total, p) => total + part(...p, eps, 40), 0);
}

// --- limits and series ------------------------------------------------------

/** What `e` gets close to as `x` goes to `at`: exact where it can be checked, or a MathUnsolvedError. */
export function limit(e, x, at, side = 0) {
  const out = limitOf(e, x, at, has(at, '#inf') ? 0 : side, 0);
  if (!out) {
    let sides = side ? [side] : [-1, 1];
    if (has(at, '#inf')) sides = [wayOf(at)];
    const alone = letters(e).join() === x && !letters(at).length;
    if (alone && !sides.some((s) => near(compileReal(e), x, evalf(at), s).length)) {
      throw new MathDomainError('There are no values close to that place, so there is no limit.');
    }
    throw new MathUnsolvedError("SparkQuill can't work out this limit.", { hint: 'Put in values close by, or draw it.' });
  }
  const flips = (k) => k.kind === '^' && isNum(k.args[0]) && k.args[0].q.sign < 0 && has(k.args[1], x);
  if (has(at, '#inf') && [...walk(e)].some(flips)) settles(e, x, evalf(at), out);
  return out;
}

/** A negative number to a growing power changes its sign all the time, so look at even and at odd powers. */
function settles(e, x, at, out) {
  const run = compileReal(e);
  const far = attempt(() => [400, 401].map((v) => run({ [x]: at < 0 ? -v : v })), MathDomainError);
  const fine = far && !has(out, '#inf') && far.every((y) => abs(y - evalf(out)) < 0.05 * max(1, abs(evalf(out))));
  if (!fine) throw new MathDomainError("The sign keeps changing, so this doesn't get close to one number.");
}

/** Three values on the way to `at`, or none when one of them doesn't exist. */
function near(run, x, at, side) {
  const out = [];
  for (const k of [3, 4, 5]) {
    const v = Number.isFinite(at) ? at + side * 10 ** -k : side * 10 ** (k - 1);
    const y = attempt(() => run({ [x]: v }), MathDomainError);
    if (y === null) return [];
    out.push(y);
  }
  return out;
}

const { abs, max } = Math;

export const APART = 'There is no limit: the two sides go to different values.';
const WAVES = "This goes up and down without end, so it doesn't get close to one number.";
const isWave = (t) => t.kind === 'f' && ['sin', 'cos', 'tan'].includes(t.name);
const isEndless = (e) => has(e, '#inf');
const wayOf = (at) => (splitCoef(at)[0].sign > 0 ? 1 : -1);
const isRoot = (f) => f.kind === '^' && f.args[1].key === HALF.key;

/** `a - b` for `a + b` with a square root in it, or null. */
export function conjugate(e) {
  if (e.kind !== '+') return null;
  const roots = e.args.filter((t) => (t.kind === '*' ? t.args : [t]).some(isRoot));
  const rest = e.args.filter((t) => !roots.includes(t));
  if (!roots.length || roots.length > 2 || (roots.length === 2 && rest.length)) return null;
  const [first, second] = roots.length === 2 ? roots : [roots[0], add(...rest)];
  return splitCoef(first)[0].sign > 0 ? sub(first, second) : sub(second, first);
}

/** A fraction with a root above or below, made longer by the conjugate: [what it was made longer with, top, bottom], or null. */
export function rationalized(e) {
  const [top, low] = asFraction(e);
  let c = conjugate(top);
  if (c) return [c, expand(mul(top, c)), mul(low, c)];
  c = conjugate(low);
  return c && [c, mul(top, c), expand(mul(low, c))];
}

/** The limit of a fraction of polynomials in `x`, whatever its other letters are: both without the factor `x - at` they share. */
function shortened(top, low, x, at) {
  const [a, b] = [top, low].map((p) => coefficients(subs(p, { [x]: add(sym(x), at) }), x));
  if (!a || !b) return null;
  const [i, j] = [a, b].map((cs) => {
    const first = cs.findIndex((c) => !isZero(simplify(c)));
    return first < 0 ? cs.length : first;
  });
  return i < j ? null : simplify(div(a[j] ?? ZERO, b[j]));
}

/** The limit of an expression with more letters: put the value in, if need be after making the fraction shorter. */
function withLetters(e, x, at) {
  const put = (way) => attempt(() => simplify(subs(way(), { [x]: at })), MathDomainError);
  const now = put(() => e);
  if (now) return now;
  const [top, low] = asFraction(together(e));
  const out = shortened(top, low, x, at);
  const made = out ? null : rationalized(div(top, low));
  if (!made) return out;
  const longer = div(made[1], made[2]);
  return put(() => longer) ?? put(() => simplify(longer));
}

/** The limit of a shortened fraction of polynomials at a zero of its bottom, or null where the bottom isn't 0. */
function atAGap(a, b, at, side) {
  const factor = [at.neg(), Q1];
  let times = 0;
  let rest;
  for (;;) {
    [b, [rest]] = polyDiv(b, factor);
    if (rest.sign) break;
    times += 1;
  }
  if (!times) return null;
  const above = polyDiv(a, factor)[1][0].sign * rest.sign > 0;
  if (!side && times % 2) throw new MathDomainError(APART);
  return above === (side >= 0 || times % 2 === 0) ? INF : NEG_INF;
}

/** Whether `e` holds a wave whose angle grows without end. */
function isWild(e, x, at, side) {
  return [...walk(e)].some((t) => {
    if (!isWave(t) || !has(t, x)) return false;
    if (isEndless(at)) return true;
    return (side ? [side] : [1, -1]).some((s) => {
      const n = near(compileReal(t.args[0]), x, evalf(at), s).map(abs);
      return n.length > 0 && n[2] > n[1] * 1.05 && n[1] * 1.05 > n[0] && n[2] > 3;
    });
  });
}

/** What the factors around a wave that never settles go to, or null when there is no such wave or it isn't a plain factor. */
function waveSize(e, x, at, side, depth) {
  const factors = e.kind === '*' ? e.args : [e];
  const waves = factors.filter((f) => {
    const base = f.kind === '^' && isInt(f.args[1]) && f.args[1].q.sign > 0 ? f.args[0] : f;
    return isWave(base) && base.name !== 'tan' && isWild(f, x, at, side);
  });
  const rest = mul(...factors.filter((f) => !waves.includes(f)));
  if (!waves.length || isWild(rest, x, at, side)) return null;
  try {
    return limitOf(rest, x, at, side, depth + 1);
  } catch (err) {
    onlyThese(err, MathDomainError);
    return INF;
  }
}

/** The limit of an expression with a wave that never settles: something squeezes it, something larger wins, or there is none. */
function waveLimit(e, x, at, side, depth) {
  if (depth > 7) return null;
  const short = simplify(e);
  if (!isWild(short, x, at, side)) return limitOf(short, x, at, side, depth + 1);
  for (const flat of [e, expand(e)]) {
    const parts = flat.kind === '+' ? flat.args : [flat];
    const wild = parts.filter((t) => isWild(t, x, at, side));
    const sizes = wild.map((t) => waveSize(t, x, at, side, depth));
    if (sizes.includes(null)) continue;
    const end = limitOf(add(...parts.filter((t) => !wild.includes(t))), x, at, side, depth + 1);
    const moving = sizes.filter((v) => !isZero(v));
    if (!end || !moving.length || (isEndless(end) && !moving.some(isEndless))) return end;
    if (moving.length === 1 && !isEndless(end)) throw new MathDomainError(WAVES);
  }
  return null;
}

/** The limit of `b^f(x)`, each side on its own. */
function exponential(e, x, at, side, depth) {
  const [base, exp] = e.args;
  const size = evalf(base);
  if (size <= 0) return null;
  const found = [];
  for (const s of side || isEndless(at) ? [side] : [-1, 1]) {
    const to = limitOf(exp, x, at, s, depth + 1);
    if (!to) return null;
    if (!isEndless(to)) found.push(simplify(power(base, to)));
    else if (size === 1) found.push(ONE);
    else found.push((to.key === INF.key) === size > 1 ? INF : ZERO);
  }
  if (found.some((f) => f.key !== found[0].key)) throw new MathDomainError(APART);
  return found[0];
}

/** Far out, a power such as 2^x beats every polynomial. */
function race(e, x, up) {
  if (e.kind !== '*') return null;
  let speed = 0;
  const rest = [];
  for (const f of e.args) {
    const steps = f.kind === '^' && has(f.args[1], x) && !has(f.args[0], x) ? coefficients(f.args[1], x) : null;
    if (!steps) rest.push(f);
    else if (steps.length !== 2 || evalf(f.args[0]) <= 0) return null;
    else speed += evalf(steps[1]) * Math.log(evalf(f.args[0])) * up;
  }
  const [a, b] = asFraction(together(mul(...rest))).map((p) => polyOf(p, x));
  if (!a || !b || abs(speed) < 1e-9) return null;
  if (speed < 0) return ZERO;
  const above = a.at(-1).sign * b.at(-1).sign > 0;
  return above === (up > 0 || (a.length - b.length) % 2 === 0) ? INF : NEG_INF;
}

/** Far out, `ax + b` against `c*sqrt(dx^2 + ex + f)`: multiply by the conjugate. */
function rootRace(e, x, up) {
  const c = conjugate(e);
  if (!c) return null;
  // the conjugate has the same root or the opposite one
  let [half, root] = [mul(HALF, sub(e, c)), mul(HALF, add(e, c))];
  if (!polyOf(half, x)) [half, root] = [root, half];
  const line = polyOf(half, x);
  const inside = polyOf(expand(mul(root, root)), x);
  if (!line || !inside || line.length !== 2 || inside.length !== 3 || inside[2].sign <= 0) return null;
  if (!line[1].mul(line[1]).eq(inside[2])) return null;
  const top = line[0].mul(line[1]).mul(new Q(2)).sub(inside[1]);
  const grows = near(compileReal(root), x, up * Infinity, up);
  if (!grows.length || grows[2] > 0 === line[1].sign * up > 0) return null; // both have the same sign, so nothing cancels
  return num(top.div(line[1].mul(new Q(2))));
}

function limitOf(e, x, at, side, depth) {
  if (!has(e, x)) return e;
  const endless = has(at, '#inf');
  if (letters(e).length > 1 || letters(at).length) return endless ? null : withLetters(e, x, at);
  if (!endless) {
    const v = attempt(
      () => {
        const value = simplify(subs(e, { [x]: at }));
        const w = evalf(value);
        const run = compileReal(e);
        const points = [side || 1, side || -1].flatMap((s) => near(run, x, evalf(at), s));
        const settles = points.every((y) => abs(y - w) < 0.05 * max(1, abs(w)) || abs(points[2] - w) < abs(points[0] - w));
        return abs(w) !== Infinity && points.length && settles ? value : null;
      },
      MathDomainError,
      MathLimitError,
    );
    if (v) return v;
  }
  if (isWild(e, x, at, side)) return waveLimit(e, x, at, side, depth);
  if (depth < 8 && e.kind === 'f' && ['atan', 'tanh', 'sin', 'cos', 'ln', 'abs'].includes(e.name)) {
    const inner = limitOf(e.args[0], x, at, side, depth + 1);
    if (inner?.key === INF.key && (e.name === 'ln' || e.name === 'abs')) return INF;
    if (inner && e.name === 'ln' && isZero(inner)) {
      let sides = side ? [side] : [-1, 1];
      if (!side && endless) sides = [wayOf(at)];
      return sides.some((s) => near(compileReal(e), x, evalf(at), s).length) ? NEG_INF : null;
    }
    if (inner && (!has(inner, '#inf') || e.name === 'atan')) return fn(e.name, inner);
  }
  if (depth < 8 && e.kind === '^' && !has(e.args[0], x)) {
    const out = exponential(e, x, at, side, depth);
    if (out) return out;
  }
  if (depth < 8 && e.kind === '*' && isNum(e.args[0])) {
    const inner = limitOf(mul(...e.args.slice(1)), x, at, side, depth + 1);
    if (inner && isEndless(inner)) return e.args[0].q.sign > 0 ? inner : neg(inner);
    return inner && mul(e.args[0], inner);
  }
  if (endless) {
    const out = race(e, x, wayOf(at)) ?? (e.kind === '+' ? rootRace(e, x, wayOf(at)) : null);
    if (out) return out;
  }
  if (depth < 8 && e.kind === '+' && endless) {
    const out = attempt(() => e.args.map((t) => limitOf(t, x, at, side, depth + 1)), MathDomainError);
    if (out && out.every((t) => t && !has(t, '#inf'))) return add(...out);
    if (out && out.every((t) => t)) {
      for (const [i, end] of out.entries()) {
        if (!isEndless(end)) continue;
        const share = limitOf(expand(div(e, e.args[i])), x, at, side, depth + 2); // what grows fastest wins
        if (share && isNum(share) && !isZero(share)) return share.q.sign > 0 ? end : neg(end);
      }
    }
  }
  let [top, low] = asFraction(together(e));
  const [a, b] = [polyOf(top, x), polyOf(low, x)];
  const up = splitCoef(at)[0].sign > 0;
  if (a && b && endless) {
    const gap = a.length - b.length;
    if (gap < 0) return ZERO;
    const lead = a.at(-1).div(b.at(-1));
    if (gap === 0) return num(lead);
    const more = lead.sign > 0 === (up || gap % 2 === 0);
    return more === up ? at : neg(at);
  }
  if (a && b && isNum(at)) return atAGap(a, b, at.q, side) ?? simplify(subs(div(top, low), { [x]: at }));
  const run = compileReal(e);
  // L'Hopital: both parts go to 0, or both grow without end
  if (depth < 5) {
    if (low.kind === 'n' && e.kind === '*') {
      const small = e.args.filter((f) => f.kind === '^' && splitCoef(f.args[1])[0].sign < 0);
      const logs = e.args.filter((f) => f.kind === 'f' && f.name === 'ln');
      const others = (list) => mul(...e.args.filter((f) => !list.includes(f)));
      if (small.length) [top, low] = [others(small), power(mul(...small), MINUS)];
      else if (logs.length) [top, low] = [mul(...logs), power(others(logs), MINUS)];
    }
    if (has(low, x)) {
      const s = side || (endless && !up ? -1 : 1);
      const parts = [top, low].map((p) => near(compileReal(p), x, evalf(at), s));
      const both = parts.every((n) => n.length);
      const falls = both && parts.every((n) => abs(n[2]) < abs(n[0]) * 0.5 + 1e-15 && abs(n[2]) < 0.2);
      const grow = both && parts.every((n) => abs(n[2]) > abs(n[0]) + 1);
      if (falls || grow) {
        const out = attempt(
          () => limitOf(simplify(div(diff(top, x), diff(low, x))), x, at, side, depth + 1),
          MathUnsolvedError,
          MathDomainError,
          MathLimitError,
        );
        if (out) return out;
      }
    }
  }
  if (e.kind === '^' && has(e.args[1], x) && has(e.args[0], x)) {
    // f^g is e^(g ln f)
    const inner = depth < 5 ? limitOf(mul(e.args[1], fn('ln', e.args[0])), x, at, side, depth + 1) : null;
    if (!inner) return null;
    if (inner.key === NEG_INF.key) return ZERO;
    return inner.key === '#inf' ? inner : power(E, inner);
  }
  let sides = [side];
  if (!side) sides = endless ? [up ? 1 : -1] : [-1, 1];
  const found = [];
  let grows = false;
  for (const s of sides) {
    const n = near(run, x, evalf(at), s);
    if (!n.length) return null;
    const [n0, n1, n2] = n.map(abs);
    grows = n2 > n1 * 1.05 && n1 * 1.05 > n0 && n2 > 3;
    if (grows) found.push(n[2] > 0 ? 1 : -1);
    else if (n2 < n1 * 0.7 && n1 * 0.7 < n0 && n2 < 0.05) found.push(0);
    else if (abs(n[2] - n[1]) < 1e-3 * max(1, n2)) {
      const q = Q.from(n[2]).limitDenominator(60).toNumber();
      if (abs(q - n[2]) >= 1e-4) return null;
      found.push(q);
    } else return null;
  }
  if (found.length === 2 && found[0] !== found[1]) throw new MathDomainError(APART);
  if (grows) return found[0] > 0 ? INF : NEG_INF;
  return num(Q.from(found[0]).limitDenominator(60));
}

/** The Taylor polynomial up to `(x - at)^order`. */
export function taylor(e, x, at, order) {
  if (order < 0 || order > 20) throw new MathLimitError('The order must be from 0 to 20.');
  const out = [];
  let d = e;
  let k = 1n;
  for (let n = 0; n <= order; n += 1) {
    if (n) {
      d = simplify(diff(d, x));
      k *= BigInt(n);
    }
    out.push(mul(num(1, k), subs(d, { [x]: at }), n ? power(sub(sym(x), at), num(n)) : ONE));
  }
  return add(...out);
}

/** A zero between two points where the sign changes, as a decimal (halving). */
export function nsolve(e, x, low, high) {
  const run = compileReal(e);
  let a = run({ [x]: low });
  const b = run({ [x]: high });
  if (a === 0) return low;
  if (b === 0) return high;
  if (a > 0 === b > 0) {
    // look for a change of sign in between
    const n = 200;
    let [last, at] = [a, low];
    let found = false;
    for (let k = 1; k <= n && !found; k += 1) {
      const v = low + ((high - low) * k) / n;
      const y = attempt(() => run({ [x]: v }), MathDomainError);
      if (y === null) continue;
      if (y > 0 !== last > 0) {
        [low, high, a] = [at, v, last];
        found = true;
      } else [last, at] = [y, v];
    }
    if (!found) throw new MathConvergenceError("The two sides don't cross between those points.", { hint: 'Draw the equation to see where to look.' });
  }
  for (let k = 0; k < 200; k += 1) {
    const mid = (low + high) / 2;
    if (mid === low || mid === high) break;
    const y = run({ [x]: mid });
    if (y === 0) return mid;
    if (y > 0 === a > 0) low = mid;
    else high = mid;
  }
  if (abs(run({ [x]: low })) > 1e6) throw new MathConvergenceError('The function jumps there instead of crossing zero.');
  return (low + high) / 2;
}

/** Points of the solution of `y' = e` from `(x0, y0)` to `x1` (Runge and Kutta's method). */
export function ode(e, x0, y0, x1, steps) {
  if (steps < 1 || steps > 10000) throw new MathLimitError('The number of steps must be from 1 to 10000.');
  const run = compileReal(e);
  const h = (x1 - x0) / steps;
  let [x, y] = [x0, y0];
  const out = [[x, y]];
  for (let n = 0; n < steps; n += 1) {
    const a = run({ x, y });
    const b = run({ x: x + h / 2, y: y + (h / 2) * a });
    const c = run({ x: x + h / 2, y: y + (h / 2) * b });
    const d = run({ x: x + h, y: y + h * c });
    y += (h / 6) * (a + 2 * b + 2 * c + d);
    x = x0 + (n + 1) * h;
    if (!Number.isFinite(y)) throw new MathConvergenceError('The solution grows without end before that point.');
    out.push([x, y]);
  }
  return out;
}

/** Where the derivative is zero: the point, the value there, and `minimum`, `maximum` or `flat`. */
export function extremes(e, x) {
  const d = simplify(diff(e, x));
  const found = solve(d, ZERO, x);
  if (found.periodic || found.everything) {
    throw new MathUnsolvedError('There are endlessly many such points.', { hint: 'Draw it to see them.' });
  }
  const run = compileReal(d);
  const place = (p) => (typeof p === 'number' ? p : evalf(p));
  const points = sortBy([...found.exact, ...found.rounded], (p) => [place(p)]);
  const marks = points.map(place);
  return points.map((p, k) => {
    const at = marks[k];
    const gap = Math.min(1, ...marks.filter((m) => m !== at).map((m) => abs(at - m))) / 2;
    const [a, b] = attempt(() => [run({ [x]: at - gap }), run({ [x]: at + gap })], MathDomainError) || [0, 0];
    let kind = 'flat';
    if (a < 0 && b > 0) kind = 'minimum';
    else if (a > 0 && b < 0) kind = 'maximum';
    return [p, typeof p === 'number' ? evalf(e, { [x]: p }) : simplify(subs(e, { [x]: p })), kind]; // numbers when there is no exact point
  });
}
