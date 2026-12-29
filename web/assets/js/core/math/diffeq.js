/**
 * Differential equations: equations that say how something changes, and leave
 * you to find out what it is. Mirrors src/sparkquill/mathkit/diffeq.py. The
 * equations come as trees, because `y(0) = 3` is no equation about numbers.
 * The tools at the end give back [value, steps, note, table].
 */
import { MathConvergenceError, MathDomainError, MathError, MathLimitError, MathSyntaxError, MathUnsolvedError } from '../errors.js';
import { Q, gcdBig, sortBy } from './rational.js';
import { asFraction, coefficients, factor, numberTree, onlyThese, simplify, solve, together } from './algebra.js';
import { diff } from './calculus.js';
// prettier-ignore
import { E, Expr, HALF, MINUS, ONE, TWO, ZERO, add, compileReal, content, decimal, div, evalf, expand, fn, fromTree, has, isInt, isNum, isZero, letters,
  mul, neg, num, power, sameValue, splitCoef, sub, subs, sym, treeOf, walk, writtenTerms } from './expr.js';
import { integrate } from './integrals.js';
import { same, toText } from './syntax.js';

const HOW = { hint: "Write it like dsolve(y' = 2x*y), or with a start: dsolve(y' = 2x*y, y(0) = 3)." };
const UNKNOWN = "SparkQuill can't solve this equation with a formula.";
const NUMBERS = { hint: 'euler and ode still find numbers, and a graph can show the slopes.' };
export const MAX_STEPS = 1000;
const MAX_ROWS = 20;
const CONSTANTS = 'CABDEFGHK';
const TRIAL = 'KLMNPQRSTUVW'; // the numbers to find for a force from outside
const FITS = [0.4, 0.9, 1.3, 1.7, 2.2, 0.15]; // where a solution is put back into its equation
const Q0 = new Q(0);
const Q1 = new Q(1);

const say = (e) => toText(treeOf(e));
const asTree = (v) => (v instanceof Expr ? treeOf(v) : v);
const eq = (left, right) => ['rel', '=', asTree(left), asTree(right)];
const parts = (e, kind) => (e.kind === kind ? e.args : [e]);
const plainName = (name) => name.replace(/'+$/, '');
const primes = (n) => "'".repeat(n);
const isE = (f) => f.kind === '^' && f.args[0].key === E.key;
const numberIn = (e) => e.args[0];
const isLow = (q) => q.sign < 0;
/** Whether it is a sum to a negative power, which goes below the line. */
const isUnder = (f) => f.kind === '^' && f.args[0].kind === '+' && isNum(f.args[1]) && isLow(numberIn(f.args[1]));
const joined = (kind, list) => (list.length === 1 ? list[0] : [kind, ...list]);

// --- reading ------------------------------------------------------------------

/** An equation with y' in it: the letters, and the start as [which derivative, at, value]. `whole` is the left side minus the right side. */
class Problem {
  constructor(y, x, order, whole, tree, start = []) {
    Object.assign(this, { y, x, order, whole, tree, start });
  }

  get names() {
    return Array.from({ length: this.order + 1 }, (_, n) => this.y + primes(n));
  }

  /** Letters for the numbers that stay open: C, or A and B. */
  constants(count) {
    const taken = new Set([...letters(this.whole), this.x, this.y, ...this.start.flatMap(([, a, b]) => [...letters(a), ...letters(b)])]);
    return [...(count === 1 ? CONSTANTS : CONSTANTS.slice(1))].filter((c) => !taken.has(c)).slice(0, count);
  }
}

/** The letters with a mark for a derivative. */
function marks(t) {
  if (t[0] === 'sym') return t[1].includes("'") ? [t[1]] : [];
  const own = t[0] === 'call' && t[1].includes("'") ? [t[1]] : [];
  return [...own, ...t.filter(Array.isArray).flatMap(marks)];
}

/** Whether a derivative such as y' stands somewhere in the tree. */
export const hasMarks = (t) => marks(t).length > 0;

/** The equation and what is known about its start. */
function read(given, most = 2) {
  const trees = [...given];
  const last = trees.at(-1);
  let x = trees.length > 1 && last[0] === 'sym' && !last[1].includes("'") ? trees.pop()[1] : null;
  const [first] = trees;
  if (first[0] === 'rel' && first[2][0] === 'call' && plainName(first[2][1]).length === 1) {
    throw new MathSyntaxError("That's only a start. The equation comes first.", HOW);
  }
  const found = marks(first);
  if (first[0] !== 'rel' || first[1] !== '=' || !found.length) {
    throw new MathSyntaxError("This needs an equation with a derivative in it, such as y' = 2x*y.", HOW);
  }
  const ys = [...new Set(found.map(plainName))];
  if (ys.length !== 1) throw new MathUnsolvedError('There are derivatives of two letters. SparkQuill solves one equation for one letter.');
  const [y] = ys;
  const order = Math.max(...found.map((m) => m.length - 1));
  if (order > most) {
    throw new MathUnsolvedError(
      most === 1 ? "SparkQuill only knows equations with y'." : "SparkQuill solves equations with y' and y'', not with higher derivatives.",
    );
  }
  const whole = sub(fromTree(first[2]), fromTree(first[3]));
  const others = letters(whole).filter((n) => plainName(n) !== y);
  x ??= (others.includes('x') && y !== 'x') || (!others.includes('t') && y === 'y') ? 'x' : 't';
  if (x === y) throw new MathSyntaxError(`The letter ${x} can't stand for both.`, HOW);
  return new Problem(
    y,
    x,
    order,
    whole,
    first,
    trees.slice(1).map((t) => condition(t, y, x)),
  );
}

function condition(t, y, x) {
  if (t[0] === 'rel' && t[1] === '=' && t[2][0] === 'call' && plainName(t[2][1]) === y && t[2].length === 3) {
    const [at, value] = [fromTree(t[2][2]), fromTree(t[3])];
    if (!has(at, x) && !has(value, x)) return [t[2][1].length - 1, at, value];
  }
  throw new MathSyntaxError(`A start is written like ${y}(0) = 3.`, HOW);
}

/** What y' is equal to. */
function byItself(p) {
  if (p.order !== 1) throw new MathUnsolvedError("This needs an equation with y' and no higher derivative.");
  const cs = coefficients(p.whole, `${p.y}'`);
  if (cs?.length !== 2) throw new MathUnsolvedError(`SparkQuill can't get ${p.y}' alone on one side.`);
  return simplify(neg(div(cs[0], cs[1])));
}

// --- writing solutions --------------------------------------------------------

/** Whether a term has e to a negative power in it. */
const fades = (e) => parts(e, '*').some((f) => isE(f) && isLow(splitCoef(f.args[1])[0]));

/** The tree of a solution the way people write it: `5 + C*e^(-2x)` and not `C/e^(2x) + 5`. */
function nice(e, open) {
  const isOpen = (t) => open.some((c) => has(t, c));
  if (e.kind === '+') {
    const all = writtenTerms(e);
    const plain = sortBy(
      all.filter((t) => !isOpen(t)),
      (t) => [Number(fades(t))],
    ).map((t) => nice(t, open));
    const rest = sortBy(all.filter(isOpen), (t) => [open.findIndex((c) => has(t, c))]).map((t) => nice(t, open));
    const swapped = plain.length && plain[0][0] === 'neg' && rest.length && rest[0][0] !== 'neg';
    const ts = swapped ? [...rest, ...plain] : [...plain, ...rest];
    const first = Math.max(
      0,
      ts.findIndex((t) => t[0] !== 'neg'),
    );
    return ['add', ts[first], ...ts.slice(0, first), ...ts.slice(first + 1)];
  }
  if (e.kind === '^' && isNum(e.args[1]) && e.args[0].kind === '+') {
    const q = numberIn(e.args[1]);
    const base = nice(e.args[0], open);
    if (q.is(1)) return base;
    if (isLow(q)) return ['div', ['num', '1'], nice(power(e.args[0], num(q.neg())), open)];
    if (q.n === 1n && q.d === 2n) return ['call', 'sqrt', base];
    if (q.n === 1n && q.d === 3n) return ['call', 'cbrt', base];
    return ['pow', base, treeOf(num(q))];
  }
  if (isE(e) && isLow(splitCoef(e.args[1])[0])) return ['pow', ['const', 'e'], treeOf(e.args[1])];
  if (e.kind !== '*') return treeOf(e);
  const exps = e.args.filter(isE);
  const sums = e.args.filter((f) => f.kind === '+');
  const lows = e.args.filter(isUnder);
  if (!lows.length && !exps.some((f) => isLow(splitCoef(f.args[1])[0])) && !sums.some(isOpen)) return treeOf(e);
  const used = new Set([...exps, ...sums, ...lows].map((f) => f.key));
  let front = treeOf(mul(...e.args.filter((f) => !used.has(f.key))));
  const isMinus = front[0] === 'neg';
  if (isMinus) [, front] = front;
  const below = [];
  if (front[0] === 'div') {
    below.push(front[2]);
    [, front] = front;
  }
  const out = same(front, ['num', '1']) ? [] : front[0] === 'mul' ? front.slice(1) : [front];
  out.push(...[...exps, ...sums].map((f) => nice(f, open)));
  let top = out.length ? joined('mul', out) : ['num', '1'];
  below.push(...lows.map((f) => nice(power(f.args[0], neg(f.args[1])), open)));
  if (below.length) top = ['div', top, joined('mul', below)];
  return isMinus ? ['neg', top] : top;
}

/** Without absolute values: the open number takes care of the sign. */
function noBars(e) {
  const changes = {};
  for (const t of walk(e)) if (t.kind === 'f' && t.name === 'abs') [changes[t.key]] = t.args;
  return simplify(subs(e, changes));
}

/** Whether the function solves the equation. */
function fits(p, f) {
  const changes = { [p.y]: f };
  let d = f;
  for (const name of p.names.slice(1)) {
    d = diff(d, p.x);
    changes[name] = d;
  }
  const left = subs(p.whole, changes);
  try {
    if (sameValue(left, ZERO)) return true;
  } catch (err) {
    onlyThese(err, MathError);
  }
  // the samples can all lie where the function has no value, so look at more places
  const names = letters(left).filter((n) => n !== p.x);
  const [run, size] = [compileReal(left), compileReal(d)];
  let good = 0;
  for (const at of [...FITS, ...FITS.map((v) => -v)]) {
    for (const c of [0.8, 3.1, -1.6]) {
      const env = { [p.x]: at, ...Object.fromEntries(names.map((n, k) => [n, c + 0.3 * k])) };
      let off;
      let big;
      try {
        off = run(env);
        big = size(env);
      } catch (err) {
        onlyThese(err, MathError);
        continue;
      }
      if (!Number.isFinite(off) || Number.isNaN(big)) continue;
      if (Math.abs(off) > 1e-7 * Math.max(1, Math.abs(big))) return false;
      good += 1;
    }
  }
  return good > 1;
}

// --- first order ---------------------------------------------------------------

/**
 * A solution: `value` for y with the open number c, or `rule`, both sides of an
 * equation that can't be solved for y. It is `pinned` when the start is already
 * in it, and `ready` when the value is in its best form.
 */
const found = (steps, value, { rule = null, note = '', pinned = false, ready = false } = {}) => ({ steps, value, rule, note, pinned, ready });

/** `g(x)` and `h(y)` with `f = g*h`, or null. */
function apart(f, x, y) {
  let [g, h, left] = [ONE, ONE, ONE];
  const put = (t) => {
    if (has(t, x) && has(t, y)) left = mul(left, t);
    else if (has(t, y)) h = mul(h, t);
    else g = mul(g, t);
  };
  for (const t of parts(factor(together(f)), '*')) {
    if (t.kind === '^' && !has(t.args[0], x) && !has(t.args[0], y) && t.args[1].kind === '+') for (const part of t.args[1].args) put(power(t.args[0], part));
    else put(t);
  }
  if (left.key === '1') return [g, h];
  for (const a of [ONE, TWO, HALF]) {
    for (const b of [ONE, TWO, HALF]) {
      try {
        const c = simplify(subs(left, { [x]: a, [y]: b }));
        const [onlyX, onlyY] = [simplify(subs(left, { [y]: b })), simplify(subs(left, { [x]: a }))];
        if (!isZero(c) && sameValue(mul(left, c), mul(onlyX, onlyY))) return [simplify(mul(g, div(onlyX, c))), simplify(mul(h, onlyY))];
      } catch (err) {
        onlyThese(err, MathError);
      }
    }
  }
  return null;
}

const putIn = (y, at, want) => `Put in the start, ${y}(${say(at)}) = ${say(want)}.`;

function plus(e, c) {
  if (e.key === '0') return ['sym', c];
  const t = treeOf(e);
  return ['add', ...(t[0] === 'add' ? t.slice(1) : [t]), ['sym', c]];
}

function separated(p, g, h, c) {
  const { x, y } = p;
  const Y = sym(y);
  const dy = sym(`${y}'`);
  const C = sym(c);
  const cs = coefficients(h, y);
  if (p.start.length && isZero(subs(h, { [y]: p.start[0][2] }))) {
    const v = p.start[0][2];
    return found([[`At ${y} = ${say(v)}, the slope is 0. So ${y} never moves away from there.`, eq(Y, v)]], v, { pinned: true });
  }
  const sort = `Everything with ${y} goes to the left, everything with ${x} to the right.`;
  if (cs?.length === 2) {
    const [a, slope] = [simplify(neg(div(cs[0], cs[1]))), simplify(mul(cs[1], g))];
    const gap = sub(Y, a);
    const inner = integrate(slope, x);
    const grown = mul(C, noBars(power(E, inner)));
    const steps = [
      [sort, eq(div(dy, gap), slope)],
      [`Integrate both sides over ${x}. On the left, ${y}' d${x} is d${y}.`, eq(fn('ln', fn('abs', gap)), ['add', treeOf(inner), ['sym', c]])],
      [`Take e to the power of both sides. e^${c} and the sign of the absolute value go into a new ${c}.`, eq(a.key === '0' ? Y : gap, nice(grown, [c]))],
    ];
    return found(steps, add(a, grown));
  }
  const roots = cs?.length === 3 ? twoRests(cs, h, y) : null;
  if (roots) {
    const [low, high] = roots;
    const slope = simplify(mul(cs[2], g));
    const inner = simplify(mul(sub(high, low), integrate(slope, x)));
    const share = div(sub(high, Y), sub(Y, low));
    let grown = mul(C, noBars(power(E, inner)));
    const both = mul(sub(Y, low), sub(high, Y));
    const steps = [
      [sort, eq(div(dy, both), simplify(neg(slope)))],
      [
        `Partial fractions and logarithms on the left. Multiplied by ${say(simplify(sub(low, high)))}, it's one logarithm.`,
        eq(fn('ln', fn('abs', share)), ['add', treeOf(inner), ['sym', c]]),
      ],
      [`Take e to the power of both sides, with a new ${c}.`, eq(share, nice(grown, [c]))],
      [`Solve for ${y}.`, null],
    ];
    if (p.start.length) {
      const [, at, want] = p.start[0];
      const e = noBars(power(E, inner));
      const k = simplify(div(sub(high, want), mul(sub(want, low), simplify(subs(e, { [x]: at })))));
      steps.splice(-1, 0, [putIn(y, at, want), eq(C, k)]);
      const [up, under] = isNum(k) ? [num(numberIn(k).n), num(numberIn(k).d)] : [k, ONE];
      grown = e;
      const made = (v, w) => simplifyTerms(add(mul(under, v), mul(up, w, grown)));
      let [top, below] = [made(high, low), made(ONE, ONE)];
      if (isBelowZero(below)) [top, below] = [simplifyTerms(neg(top)), simplifyTerms(neg(below))];
      const by = num(Q1.div(shared(top.key === '0' ? Q1 : content(top), content(below))));
      return found(steps, div(expand(mul(by, top)), expand(mul(by, below))), { pinned: true, ready: true });
    }
    return found(steps, div(add(high, mul(low, grown)), add(ONE, grown)), { note: lost(y, [low]) });
  }
  const over = simplify(div(ONE, h));
  const [up, right] = [integrate(over, y), integrate(g, x)];
  const steps = [
    [sort, eq(mul(dy, over), g)],
    [`Integrate both sides. One + ${c} is enough.`, eq(up, plus(right, c))],
  ];
  let note = '';
  try {
    const zeros = solve(h, ZERO, y);
    note = zeros.everything || zeros.periodic ? '' : lost(y, zeros.exact);
  } catch (err) {
    onlyThese(err, MathError);
  }
  return undone(p, up, right, c, steps, note);
}

/** Whether most of the terms are subtracted. */
const isBelowZero = (e) => writtenTerms(e).reduce((n, t) => n + (splitCoef(t)[0].sign > 0 ? 1 : -1), 0) < 0;

/** The largest number that both are whole multiples of. */
function shared(a, b) {
  const low = (a.d / gcdBig(a.d, b.d)) * b.d;
  return new Q(gcdBig((a.n * low) / a.d, (b.n * low) / b.d), low);
}

function lost(y, values) {
  if (!values.length || values.some((v) => has(v, '#i'))) return '';
  const names = values.map((v) => `${y} = ${say(v)}`);
  const said = names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names.at(-1)}` : names[0];
  const isOne = names.length === 1;
  return `${said} ${isOne ? 'is a solution' : 'are solutions'}, too. Dividing lost ${isOne ? 'it' : 'them'}, because there you divide by 0.`;
}

/** The two places where a quadratic slope is 0. */
function twoRests(cs, h, y) {
  if (cs[0].key === '0') return cs[1].key === '0' ? null : [ZERO, simplify(neg(div(cs[1], cs[2])))];
  if (!cs.every(isNum)) return null;
  const { exact } = solve(h, ZERO, y);
  if (exact.length !== 2 || exact.some((r) => has(r, '#i'))) return null;
  return sortBy(exact, (r) => [evalf(r)]);
}

function numberInFront(e, y) {
  if (e.kind !== '*') return [ONE, e];
  return [mul(...e.args.filter((f) => !has(f, y))), mul(...e.args.filter((f) => has(f, y)))];
}

/** Solves `up(y) = right(x) + C` for y, one step after the other. */
function undone(p, up, integral, c, steps, note) {
  const { x, y } = p;
  let [left, right] = [up, integral];
  // what is only multiplied or added goes first, and C takes it in
  for (;;) {
    const [k, rest] = numberInFront(left, y);
    const loose = left.kind === '+' ? left.args.filter((t) => !has(t, y)) : [];
    if (loose.length) [left, right] = [sub(left, add(...loose)), sub(right, add(...loose))];
    else if (k.key !== '1') [left, right] = [rest, expand(div(right, k))];
    else break;
  }
  right = right.key === '0' ? ZERO : simplify(right);
  let opened = add(right, sym(c));
  if (left.key !== up.key) steps.push([`Tidy up. A number times ${c} is just another ${c}.`, eq(left, plus(right, c))]);
  const pinned = p.start.length > 0;
  if (pinned) {
    const [, at, want] = p.start[0];
    const value = simplify(sub(subs(left, { [y]: want }), subs(right, { [x]: at })));
    steps.push([putIn(y, at, want), eq(sym(c), value)]);
    opened = add(right, value);
  }
  const [out, middle] = peel(left, opened, y, pinned ? p.start[0][2] : null);
  if (out) return found(steps, out, { note, pinned });
  const rule = [treeOf(left), pinned ? treeOf(simplify(opened)) : plus(right, c)];
  const why = middle
    ? `With a start, you know which of the two roots ${y} is.`
    : `This can't be solved for ${y} with the functions here, so the equation is the answer.`;
  return found(steps, null, { rule, note: note || why, pinned });
}

const BACK = {
  ln: (v) => power(E, v),
  atan: (v) => fn('tan', v),
  asin: (v) => fn('sin', v),
  asinh: (v) => fn('sinh', v),
  tanh: (v) => fn('atanh', v),
  sinh: (v) => fn('asinh', v),
};

/** y from `left(y) = right`. The second value is given when only the sign of a root is open. */
function peel(from, to, y, start) {
  let [left, right] = [from, to];
  while (left.key !== y) {
    const [k, rest] = numberInFront(left, y);
    if (k.key !== '1') [left, right] = [rest, div(right, k)];
    else if (left.kind === '+') {
      const mine = left.args.filter((t) => has(t, y));
      if (mine.length !== 1) return [null, null];
      [left, right] = [mine[0], sub(right, add(...left.args.filter((t) => !has(t, y))))];
    } else if (isE(left)) [left, right] = [left.args[1], fn('ln', right)];
    else if (left.kind === '^' && isNum(left.args[1])) {
      const q = numberIn(left.args[1]);
      let root = power(right, num(Q1.div(q)));
      if (q.n % 2n === 0n) {
        if (!start) return [null, root];
        if (evalf(subs(left.args[0], { [y]: start })) < 0) root = neg(root);
      }
      [left, right] = [left.args[0], root];
    } else if (left.kind === 'f' && Object.hasOwn(BACK, left.name) && left.args[0].kind !== 'f') [left, right] = [left.args[0], BACK[left.name](right)];
    else return [null, null];
  }
  return [right, null];
}

function linear(p, cs, c) {
  const { x, y } = p;
  const Y = sym(y);
  const [lean, push] = [simplify(neg(cs[1])), simplify(cs[0])];
  const total = integrate(lean, x);
  const helper = noBars(power(E, total));
  const both = simplify(mul(helper, push));
  const inner = integrate(both, x);
  const steps = [
    [`Bring it into the form ${y}' + p*${y} = q.`, eq(['add', ['sym', `${y}'`], treeOf(mul(lean, Y))], push)],
    [`The helpful factor is e to the power of the integral of p, which is ${say(total)}.`, treeOf(helper)],
    [`Multiply by it. The left side is now the derivative of the factor times ${y}.`, eq(['call', 'diff', treeOf(mul(helper, Y)), ['sym', x]], both)],
    ['Integrate both sides.', eq(mul(helper, Y), plus(inner, c))],
    [`Divide by ${say(helper)}.`, null],
  ];
  return found(steps, add(expand(simplify(div(inner, helper))), mul(sym(c), simplify(div(ONE, helper)))));
}

const newLetter = (x, y, c) => [...'vuw'].find((v) => ![x, y, c].includes(v));

/** `y' = p*y + q*y^n`: with v = y^(1 - n) it becomes linear. */
function bernoulli(p, f, c) {
  const { x, y } = p;
  const groups = new Map();
  for (const t of writtenTerms(expand(f))) {
    let n = Q0;
    const rest = [];
    for (const part of parts(t, '*')) {
      if (part.key === y) n = n.add(Q1);
      else if (part.kind === '^' && part.args[0].key === y && isNum(part.args[1])) n = n.add(numberIn(part.args[1]));
      else if (has(part, y)) return null;
      else rest.push(part);
    }
    const key = n.toString();
    if (!groups.has(key)) groups.set(key, [n, []]);
    groups.get(key)[1].push(mul(...rest));
  }
  if (groups.size !== 2 || !groups.has('1') || groups.has('0')) return null;
  const [n, others] = [...groups.values()].find(([q]) => !q.is(1));
  const [one, other] = [add(...groups.get('1')[1]), add(...others)];
  const k = num(Q1.sub(n));
  const v = newLetter(x, y, c);
  const inner = new Problem(v, x, 1, sub(sym(`${v}'`), mul(k, add(mul(one, sym(v)), other))), null);
  const inside = first(inner, c);
  if (!inside.value) return null;
  const letter = power(sym(y), k);
  const steps = [
    [
      `With the new letter ${v} = ${say(letter)}, the equation becomes linear. ${v}' is ${say(mul(k, power(sym(y), num(n.neg()))))}*${y}'.`,
      eq(sym(`${v}'`), byItself(inner)),
    ],
    ...inside.steps,
    ['So:', eq(sym(v), nice(inside.value, [c]))],
  ];
  return backTo(p, letter, inside.value, c, steps, n.sign > 0 ? `${y} = 0 is a solution, too.` : '');
}

/** From a new letter back to y, when `left` is what the letter stands for. */
function backTo(p, left, inside, c, steps, note) {
  const { x, y } = p;
  let value = inside;
  steps.push([`Put ${y} back in.`, eq(left, nice(value, [c]))]);
  const pinned = p.start.length > 0;
  if (pinned) {
    const [, at, want] = p.start[0];
    const k = openNumber(subs(value, { [x]: at }), simplify(subs(left, { [y]: want, [x]: at })), c);
    steps.push([putIn(y, at, want), eq(sym(c), k)]);
    value = simplify(subs(value, { [c]: k }));
  }
  const [out] = peel(left, value, y, pinned ? p.start[0][2] : null);
  return out ? found(steps, out, { note, pinned }) : found(steps, null, { rule: [treeOf(left), nice(value, [c])], note, pinned });
}

/** The number c that makes `e` equal to `want`. */
function openNumber(e, want, c) {
  const s = solve(e, want, c);
  if (s.everything || !s.exact.length) throw new MathDomainError('No solution of this kind goes through the start.');
  return s.exact[0];
}

/** A slope that only depends on y/x: the new letter v = y/x. */
function sameScale(p, f, c) {
  const { x, y } = p;
  const v = newLetter(x, y, c);
  const inside = subs(f, { [y]: mul(sym(v), sym(x)) });
  let shape = simplify(inside);
  if (has(shape, x)) {
    shape = simplify(subs(inside, { [x]: ONE }));
    if (!sameValue(shape, inside)) return null;
  }
  const inner = new Problem(v, x, 1, sub(sym(`${v}'`), div(sub(shape, sym(v)), sym(x))), null);
  const got = first(inner, c);
  const steps = [
    [`The slope only depends on ${y}/${x}. Call it ${v}, so ${y} = ${x}*${v} and ${y}' = ${v} + ${x}*${v}'.`, eq(sym(`${v}'`), byItself(inner))],
    ...got.steps,
  ];
  const ratio = div(sym(y), sym(x));
  const note = got.note.replaceAll(`${v} = `, `${y}/${x} = `);
  if (got.value) {
    steps.push(['So:', eq(sym(v), nice(got.value, [c]))]);
    return backTo(p, ratio, got.value, c, steps, note);
  }
  const left = subs(fromTree(got.rule[0]), { [v]: ratio });
  let right = fromTree(got.rule[1]);
  const pinned = p.start.length > 0;
  if (pinned) {
    const [, at, want] = p.start[0];
    const k = openNumber(subs(right, { [x]: at }), simplify(subs(left, { [y]: want, [x]: at })), c);
    steps.push([putIn(y, at, want), eq(sym(c), k)]);
    right = simplify(subs(right, { [c]: k }));
    const [out] = peel(left, right, y, want);
    if (out) return found(steps, simplify(out), { pinned });
  }
  return found(steps, null, { rule: [treeOf(left), nice(right, [c])], note, pinned });
}

/** `M + N*y' = 0` when M and N are the slopes of one function of x and y. */
function exact(p, c) {
  const { x, y } = p;
  let [m, n] = coefficients(p.whole, `${y}'`);
  if (!sameValue(diff(m, y), diff(n, x))) {
    const [up, below] = asFraction(together(byItself(p)));
    [m, n] = [neg(up), below];
    if (!sameValue(diff(m, y), diff(n, x))) return null;
  }
  const part = has(m, x) ? integrate(m, x) : mul(m, sym(x));
  const rest = simplify(sub(n, diff(part, y)));
  let whole = expand(simplify(add(part, rest.key === '0' ? ZERO : integrate(rest, y))));
  const steps = [
    [`Everything on one side: M + N*${y}' = 0.`, eq(['add', treeOf(m), ['mul', treeOf(n), ['sym', `${y}'`]]], ZERO)],
    [`The derivative of M for ${y} and of N for ${x} are the same, so both come from one function F.`, eq(sym('F'), whole)],
    ['The equation says that F never changes.', eq(whole, sym(c))],
  ];
  if (whole.kind === '+' && !content(whole).is(1)) {
    whole = expand(div(whole, num(content(whole))));
    steps.push([`Tidy up. A number times ${c} is just another ${c}.`, eq(whole, sym(c))]);
  }
  let right = sym(c);
  if (p.start.length) {
    const [, at, want] = p.start[0];
    right = simplify(subs(whole, { [x]: at, [y]: want }));
    steps.push([putIn(y, at, want), eq(sym(c), right)]);
  }
  return found(steps, null, { rule: [treeOf(whole), treeOf(right)], pinned: p.start.length > 0 });
}

/** A way that works for an equation with y'. */
function first(p, c) {
  const { x, y } = p;
  const f = byItself(p);
  if (!has(f, y)) {
    const inner = f.key === '0' ? ZERO : integrate(f, x);
    return found([[`There's no ${y} on the right side, so integrate.`, eq(sym(y), plus(inner, c))]], add(inner, sym(c)));
  }
  const split = apart(f, x, y);
  const cs = coefficients(f, y);
  const ways = [
    split && (() => separated(p, ...split, c)),
    cs?.length === 2 && (() => linear(p, cs, c)),
    () => bernoulli(p, f, c),
    () => exact(p, c),
    () => sameScale(p, f, c),
  ];
  let rule = null;
  for (const way of ways.filter(Boolean)) {
    let got;
    try {
      got = way();
    } catch (err) {
      onlyThese(err, MathUnsolvedError, MathLimitError);
      continue;
    }
    if (got && !got.value)
      rule ??= got; // good, but a formula for y is better
    else if (got && fits(p, got.value)) return got;
  }
  if (rule) return rule;
  throw new MathUnsolvedError(UNKNOWN, NUMBERS);
}

function solveFirst(p) {
  const { x, y } = p;
  if (p.start.length > 1 || p.start[0]?.[0]) throw new MathSyntaxError(`An equation with ${y}' needs one start, such as ${y}(0) = 3.`);
  const [c] = p.constants(1);
  const f = byItself(p);
  const got = first(p, c);
  const steps = [...got.steps];
  if (!same(p.tree[2], ['sym', `${y}'`])) steps.unshift([`Get ${y}' alone.`, eq(sym(`${y}'`), f)]);
  if (!got.value) {
    const value = ['rel', '=', ...got.rule];
    if (!same(steps.at(-1)[1], value)) steps.push(['So this is the answer:', value]);
    return [value, steps, got.note, null];
  }
  let out = got.value;
  const hasStart = p.start.length > 0;
  if (hasStart && !got.pinned) {
    const [, at, want] = p.start[0];
    const here = simplify(subs(out, { [x]: at }));
    const k = openNumber(here, want, c);
    steps.push([`All solutions together: ${y} = ${toText(nice(out, [c]))}. ${putIn(y, at, want)}`, eq(here, want)]);
    steps.push([`Solve for ${c}.`, eq(sym(c), k)]);
    out = subs(out, { [c]: k });
  }
  if (hasStart && !got.ready) out = short(out);
  const note = hasStart ? '' : got.note;
  const value = eq(sym(y), nice(out, hasStart ? [] : [c]));
  if (steps.at(-1)[1] === null) steps.push([steps.pop()[0], value]);
  else if (!same(steps.at(-1)[1], value)) steps.push([hasStart ? 'So this is the function:' : note ? 'So:' : 'So these are all the solutions:', value]);
  return [value, steps, note, null];
}

/** A solution without open numbers, tidied, as long as it still says the same. */
function short(e) {
  let out = simplify(e);
  if (['*', '^'].includes(out.kind) && parts(out, '*').some(isUnder)) out = wholeBelow(out);
  const wide = expand(out);
  return wide.kind === '+' && [...say(wide)].length <= [...say(out)].length ? wide : out;
}

/** `100/(1 + 4e^(-x))` and not `1/(1/100 + e^(-x)/25)`: whole numbers below, and as small as they can be. */
function wholeBelow(e) {
  const [front, rest] = splitCoef(e);
  const list = [...parts(rest, '*')];
  for (const [i, f] of list.entries()) {
    if (f.kind !== '^' || f.args[0].kind !== '+' || f.args[1].key !== '-1' || !f.args[0].args.some(isNum)) continue;
    const size = content(f.args[0]);
    const both = f.args[0].args.find(isNum).q.sign < 0 ? size.neg() : size; // the number below is positive
    const q = front.div(both);
    list[i] = power(add(...f.args[0].args.map((t) => mul(num(new Q(q.d).div(both)), t))), MINUS);
    return mul(num(new Q(q.n)), ...list);
  }
  return e;
}

// --- second order ---------------------------------------------------------------

/** `[b, a]` when `e` is `a*x + b`. */
function straight(e, x) {
  const cs = coefficients(e, x);
  return cs?.length === 2 ? cs : null;
}

/** The force from outside in pieces [power of x, alpha, beta, number in front of cos, and of sin], or null. */
function pull(e, x) {
  const out = [];
  for (const t of writtenTerms(expand(e))) {
    let [n, alpha, beta, wave] = [0, ZERO, ZERO, ''];
    const rest = [ONE];
    for (const f of parts(t, '*')) {
      const cs = isE(f) ? straight(f.args[1], x) : f.kind === 'f' && ['sin', 'cos'].includes(f.name) ? straight(f.args[0], x) : null;
      if (!has(f, x)) rest.push(f);
      else if (f.key === x) n += 1;
      else if (f.kind === '^' && f.args[0].key === x && isInt(f.args[1]) && numberIn(f.args[1]).n > 0n && numberIn(f.args[1]).n <= 8n) {
        n += Number(numberIn(f.args[1]).n);
      } else if (isE(f) && cs) {
        alpha = add(alpha, cs[1]);
        rest.push(power(E, cs[0]));
      } else if (cs && !wave && cs[0].key === '0') [wave, beta] = [f.name, cs[1]];
      else return null;
    }
    const k = mul(...rest);
    out.push([n, alpha, beta, wave === 'sin' ? ZERO : k, wave === 'sin' ? k : ZERO]);
  }
  return out;
}

const timesI = (a, b) => [add(mul(a[0], b[0]), neg(mul(a[1], b[1]))), add(mul(a[0], b[1]), mul(a[1], b[0]))];

function over(a, b) {
  const size = add(mul(b[0], b[0]), mul(b[1], b[1]));
  return timesI(a, [b[0], neg(b[1])]).map((v) => simplify(div(v, size)));
}

/** n(n - 1)..., with `count` factors. */
const falling = (n, count) => Array.from({ length: count }, (_, i) => n - i).reduce((a, b) => a * b, 1);

/**
 * One solution for a push of the form polynomial times e^(alpha*x) times a wave, worked out with complex numbers.
 * Gives the function, the trial function as trees, and the values of its letters.
 */
function answerTo(pieces, a, b, c, x) {
  const groups = new Map();
  for (const piece of pieces) {
    const key = `${piece[1].key}|${piece[2].key}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(piece);
  }
  const X = sym(x);
  const [trial, values, names] = [[], [], [...TRIAL]];
  let total = ZERO;
  for (const group of groups.values()) {
    const [, alpha, beta] = group[0];
    const top = Math.max(...group.map((g) => g[0]));
    const sumOf = (n, k) => add(...group.filter((g) => g[0] === n).map((g) => g[k]));
    const want = Array.from({ length: top + 1 }, (_, n) => [sumOf(n, 3), neg(sumOf(n, 4))]);
    const s = [alpha, beta];
    const square = timesI(s, s);
    const at = [0, 1].map((i) => simplify(add(mul(a, square[i]), mul(b, s[i]), i ? ZERO : c)));
    const slope = [0, 1].map((i) => simplify(add(mul(TWO, a, s[i]), i ? ZERO : b)));
    const bend = [mul(TWO, a), ZERO];
    const isNil = (v) => isZero(v[0]) && isZero(v[1]);
    const hits = !isNil(at) ? 0 : !isNil(slope) ? 1 : 2;
    const d = Array.from({ length: top + 5 }, () => [ZERO, ZERO]);
    for (let k = top; k >= 0; k -= 1) {
      // x^k on both sides gives the number in front of x^(k + hits)
      let rest = want[k];
      for (const [order, by] of [
        [1, slope],
        [2, bend],
      ]) {
        if (order <= hits || k + order > top + hits) continue;
        const m = num(falling(k + order, order), falling(order, order));
        const part = timesI(d[k + order], by);
        rest = rest.map((v, i) => sub(v, mul(m, part[i])));
      }
      const m = num(falling(k + hits, hits), falling(hits, hits));
      d[k + hits] = over(
        rest,
        [at, slope, bend][hits].map((v) => mul(m, v)),
      );
    }
    const grow = power(E, mul(alpha, X));
    const waves = beta.key === '0' ? [null] : ['cos', 'sin'].map((w) => fn(w, mul(beta, X)));
    for (const [part, wave] of waves.entries()) {
      const row = [];
      for (let k = top + hits; k >= hits; k -= 1) {
        const v = part ? neg(d[k][1]) : d[k][0];
        const letter = names.shift();
        if (!letter) throw new MathLimitError('That is too long for a trial function.');
        values.push(eq(sym(letter), simplify(v)));
        row.push(treeOf(mul(sym(letter), power(X, num(k - hits)))));
        total = add(total, mul(v, power(X, num(k)), grow, ...(wave ? [wave] : [])));
      }
      const made = [joined('add', row)];
      if (hits) made.unshift(treeOf(power(X, num(hits))));
      if (alpha.key !== '0') made.push(nice(grow, []));
      if (wave) made.push(treeOf(wave));
      trial.push(joined('mul', made));
    }
  }
  return [simplifyTerms(total), trial, values];
}

/** Each term on its own, so that sums of waves stay sums of waves. */
function simplifyTerms(e) {
  return add(
    ...writtenTerms(expand(e)).map((t) => {
      const [k, rest] = splitCoef(t);
      return mul(simplify(rest), num(k));
    }),
  );
}

/** Half the distance between the two solutions of a quadratic equation. */
function halfGap(under, size, a) {
  const gap = simplify(div(power(size > 0 ? under : neg(under), HALF), mul(TWO, a)));
  return evalf(gap) < 0 ? simplify(neg(gap)) : gap;
}

/** The two building blocks of the solutions, and how they were found. */
function characteristic(a, b, c, x) {
  const [r, X] = [sym('r'), sym(x)];
  const line = add(mul(a, power(r, TWO)), mul(b, r), c);
  const steps = [[`Try e^(r*${x}). Every derivative brings down one r, so r has to solve this:`, eq(line, ZERO)]];
  const under = simplify(sub(mul(b, b), mul(num(4), a, c)));
  if (letters(under).length) throw new MathUnsolvedError('The numbers in front have to be known, so that SparkQuill can tell which case it is.');
  const middle = simplify(div(neg(b), mul(TWO, a)));
  const size = evalf(under);
  const grow = power(E, mul(middle, X));
  if (isZero(under)) {
    steps.push([`There's only one r. Then ${x} times the function is the second one.`, eq(r, middle)]);
    return [grow, mul(X, grow), steps, [1, middle, ZERO]];
  }
  const gap = halfGap(under, size, a);
  if (size > 0) {
    const [high, low] = [simplify(add(middle, gap)), simplify(sub(middle, gap))];
    steps.push(['Two solutions, so two building blocks.', ['or', eq(r, high), eq(r, low)]]);
    return [power(E, mul(high, X)), power(E, mul(low, X)), steps, [2, high, low]];
  }
  const root = gap.key === '1' ? ['const', 'i'] : ['mul', treeOf(gap), ['const', 'i']];
  const real = middle.key === '0' ? '' : 'the real part gives e to a power, and ';
  steps.push([`Two complex solutions. By Euler's formula, ${real}the i gives waves.`, eq(r, ['pm', treeOf(middle), root])]);
  return [mul(grow, fn('cos', mul(gap, X))), mul(grow, fn('sin', mul(gap, X))), steps, [0, middle, gap]];
}

/** `A*u + B*w` with what both share in front. */
function blocks(u, w, kind, x, [a, b]) {
  const X = sym(x);
  if (kind[0] === 1) return mul(add(a, mul(b, X)), power(E, mul(kind[1], X)));
  if (kind[0] === 0 && kind[1].key !== '0') {
    const v = mul(kind[2], X);
    return mul(power(E, mul(kind[1], X)), add(mul(a, fn('cos', v)), mul(b, fn('sin', v))));
  }
  return add(mul(a, u), mul(b, w));
}

function solveSecond(p) {
  const { x, y } = p;
  const top = coefficients(p.whole, `${y}''`);
  if (top?.length !== 2) throw new MathUnsolvedError(`SparkQuill can't get ${y}'' alone on one side.`);
  const middle = coefficients(top[0], `${y}'`);
  const low = middle && middle.length < 3 ? coefficients(middle[0], y) : null;
  let b = middle?.length === 2 ? middle[1] : ZERO;
  if (!low || low.length > 2 || [top[1], b].some((v) => has(v, y) || has(v, `${y}'`)) || has(low.at(-1), y)) {
    throw new MathUnsolvedError(`SparkQuill solves equations with ${y}'' only when ${y}, ${y}' and ${y}'' stand alone, with numbers in front.`);
  }
  let [a, c, push] = [simplify(top[1]), low.length === 2 ? low[1] : ZERO, simplify(neg(low[0]))];
  const names = p.constants(2);
  if (![0, 2].includes(p.start.length)) {
    throw new MathSyntaxError(`An equation with ${y}'' needs two facts to start from, such as ${y}(0) = 1 and ${y}'(0) = 0.`);
  }
  let made;
  if ([a, b, c].some((v) => has(v, x))) made = withPowers(p, a, b, c, push);
  else {
    if (isLow(splitCoef(a)[0])) [a, b, c, push] = [a, b, c, push].map(neg);
    if (isZero(b) && isZero(c)) return twice(p, simplify(div(push, a)), names);
    made = characteristic(a, b, c, x);
  }
  const [u, w, steps, kind] = made;
  const open = names.map(sym);
  let extra = ZERO;
  if (push.key !== '0') {
    steps.push([`Without ${say(push)} on the right side, these are the solutions.`, eq(sym(y), nice(blocks(u, w, kind, x, open), names))]);
    const pieces = pull(push, x);
    if (pieces) {
      const [answer, trial, values] = answerTo(pieces, a, b, c, x);
      extra = answer;
      const isExtra = trial.some((t) => t[0] === 'mul' && (same(t[1], ['sym', x]) || same(t[1], ['pow', ['sym', x], ['num', '2']])));
      const why = isExtra ? ` The usual trial function already solves the left side, so there's an extra ${x}.` : '';
      steps.push([`One more function is enough for the right side. Try one of the same kind, with open numbers.${why}`, eq(sym(y), joined('add', trial))]);
      steps.push(['Put it in and compare both sides.', joined('seq', values)]);
    } else extra = varied(u, w, a, push, x, steps);
  }
  const out = add(extra, blocks(u, w, kind, x, open));
  if (!fits(p, out)) throw new MathUnsolvedError(UNKNOWN, NUMBERS);
  return withStart(p, out, { u, w, kind, extra, names, steps });
}

function twice(p, push, names) {
  const once = push.key === '0' ? ZERO : integrate(push, p.x);
  const both = once.key === '0' ? ZERO : integrate(once, p.x);
  const X = sym(p.x);
  const out = add(both, mul(sym(names[0]), X), sym(names[1]));
  const steps = [[`There's no ${p.y} and no ${p.y}' in it, so integrate twice.`, eq(sym(`${p.y}'`), plus(once, names[0]))]];
  if (!fits(p, out)) throw new MathUnsolvedError(UNKNOWN, NUMBERS);
  return withStart(p, out, { u: X, w: ONE, kind: [3], extra: both, names, steps });
}

/** `a*x^2*y'' + b*x*y' + c*y = 0`: powers of x solve it. */
function withPowers(p, a, b, c, push) {
  const [x, r] = [sym(p.x), sym('r')];
  const [a0, b0, c0] = [simplify(div(a, power(x, TWO))), simplify(div(b, x)), simplify(c)];
  if ([a0, b0, c0].some((v) => has(v, p.x)) || push.key !== '0' || letters(add(a0, b0, c0)).length) {
    throw new MathUnsolvedError(`SparkQuill solves equations with ${p.y}'' only when there are numbers in front of ${p.y}, ${p.y}' and ${p.y}''.`, NUMBERS);
  }
  const line = expand(add(mul(a0, r, sub(r, ONE)), mul(b0, r), c0));
  const steps = [[`The powers of ${p.x} fit the derivatives, so try ${p.x}^r.`, eq(line, ZERO)]];
  const [h0, h1] = coefficients(line, 'r');
  const under = simplify(sub(mul(h1, h1), mul(num(4), a0, h0)));
  const middle = simplify(div(neg(h1), mul(TWO, a0)));
  const log = fn('ln', x);
  const base = power(x, middle);
  if (isZero(under)) {
    steps.push([`There's only one r. Then ln(${p.x}) times the function is the second one.`, eq(r, middle)]);
    return [base, mul(log, base), steps, [3]];
  }
  const gap = halfGap(under, evalf(under), a0);
  if (evalf(under) < 0) {
    steps.push([`Two complex solutions, so there are waves of ln(${p.x}).`, eq(r, ['pm', treeOf(middle), ['mul', treeOf(gap), ['const', 'i']]])]);
    return [mul(base, fn('cos', mul(gap, log))), mul(base, fn('sin', mul(gap, log))), steps, [3]];
  }
  const [high, low] = [simplify(add(middle, gap)), simplify(sub(middle, gap))];
  steps.push(['Two solutions, so two building blocks.', ['or', eq(r, high), eq(r, low)]]);
  return [power(x, high), power(x, low), steps, [3]];
}

/** One solution for any push: the numbers in front of the building blocks become functions. */
function varied(u, w, a, push, x, steps) {
  const wronskian = simplify(sub(mul(u, diff(w, x)), mul(w, diff(u, x))));
  const share = simplify(div(push, mul(a, wronskian)));
  const [one, two] = [w, u].map((f) => integrate(simplify(mul(f, share)), x));
  steps.push([
    `No trial function fits ${say(push)}. Let the numbers in front of the building blocks change with ${x}. These are the two functions, from integrals:`,
    ['seq', treeOf(simplify(neg(one))), treeOf(two)],
  ]);
  return simplify(sub(mul(two, w), mul(one, u)));
}

function withStart(p, out, { u, w, kind, extra, names, steps }) {
  const { x, y } = p;
  const value = eq(sym(y), nice(out, names));
  if (!p.start.length) return [value, [...steps, ['So these are all the solutions:', value]], '', null];
  steps.push(['All solutions together:', value]);
  const [A, B] = names.map(sym);
  const rows = p.start.map(([order, at, want]) => {
    if (order > 1) throw new MathSyntaxError(`A start is a value of ${y} or ${y}'.`);
    const here = [u, w, extra].map((f) => simplify(subs(order ? diff(f, x) : f, { [x]: at })));
    const line = add(here[2], mul(here[0], A), mul(here[1], B));
    steps.push([`Put in ${y}${primes(order)}(${say(at)}) = ${say(want)}.`, eq(nice(line, names), want)]);
    return [here[0], here[1], simplify(sub(want, here[2]))];
  });
  const [[a, b, e], [c, d, f]] = rows;
  const det = simplify(sub(mul(a, d), mul(b, c)));
  if (isZero(det)) {
    const isFree = isZero(sub(mul(a, f), mul(c, e))) && isZero(sub(mul(b, f), mul(d, e)));
    throw new MathUnsolvedError(isFree ? 'Infinitely many solutions fit both facts.' : 'No solution fits both facts.');
  }
  const got = [simplify(div(sub(mul(e, d), mul(b, f)), det)), simplify(div(sub(mul(a, f), mul(e, c)), det))];
  steps.push([`Solve for ${names[0]} and ${names[1]}.`, ['seq', eq(A, got[0]), eq(B, got[1])]]);
  const done = eq(sym(y), nice(add(extra, blocks(u, w, kind, x, got)), []));
  return [done, [...steps, ['Put them in.', done]], '', null];
}

/** The slope and the start of an equation with y', for a drawing with the letters x and y. Null when there's nothing to draw. */
export function pictured(trees) {
  const p = read(trees, 1);
  const f = byItself(p);
  if (letters(f).some((n) => n !== p.x && n !== p.y)) return null;
  const slope = subs(f, { [p.x]: sym('x'), [p.y]: sym('y') });
  const [start] = p.start;
  const isKnown = start && !start[0] && !letters(add(start[1], start[2])).length;
  return { slope, start: isKnown ? [start[1], start[2]] : null };
}

// --- the tools --------------------------------------------------------------------

/** The functions that solve a differential equation, or the one through a start. */
export function dsolve(...trees) {
  const p = read(trees);
  return p.order === 1 ? solveFirst(p) : solveSecond(p);
}

/** Whether a function solves a differential equation: its derivatives are put in. */
export function isSolution(f, ...trees) {
  const p = read(trees);
  const { x, y } = p;
  const e = fromTree(f[0] === 'rel' && f[1] === '=' && same(f[2], ['sym', y]) ? f[3] : f);
  if (has(e, y)) throw new MathSyntaxError(`The function has to be written without ${y}, such as ${y} = ${x}^2.`);
  const steps = [];
  const changes = { [y]: e };
  let d = e;
  for (const [k, name] of p.names.slice(1).entries()) {
    d = simplify(diff(d, x));
    changes[name] = d;
    steps.push([`Take the derivative${k ? ' again' : ''}.`, eq(sym(name), d)]);
  }
  const [left, right] = p.tree.slice(2).map((t) => simplify(subs(fromTree(t), changes)));
  let good = sameValue(left, right) || isZero(simplify(sub(left, right)));
  const verdict = good ? `Both sides are the same for every ${x}.` : 'The two sides are not the same.';
  steps.push([`Put everything into the equation. ${verdict}`, ['rel', good ? '=' : '!=', treeOf(left), treeOf(right)]]);
  for (const [order, at, want] of p.start) {
    let g = e;
    for (let k = 0; k < order; k += 1) g = diff(g, x);
    const here = simplify(subs(g, { [x]: at }));
    const isFine = sameValue(here, want);
    good = good && isFine;
    const said = `${y}${primes(order)}(${say(at)}) is ${say(here)}`;
    steps.push([isFine ? `The start fits, too: ${said}.` : `The start does not fit: ${said}, not ${say(want)}.`, null]);
  }
  return [good, steps, '', null];
}

/** What every method with steps needs: the problem, the slope as an expression, the start, the width and the number of steps. */
export function opening(equation, start, endTree, countTree) {
  const p = read([equation, start], 1);
  const f = byItself(p);
  if (letters(f).some((n) => n !== p.x && n !== p.y)) throw new MathSyntaxError(`Only ${p.x} and ${p.y} can be in the equation.`);
  const [end, count] = [fromTree(endTree), fromTree(countTree)];
  const n = isInt(count) ? Number(numberIn(count).n) : 0;
  if (n < 1 || n > MAX_STEPS) throw new MathLimitError(`The number of steps is a whole number from 1 to ${MAX_STEPS}.`);
  if (!p.start.length || p.start[0][0]) throw new MathSyntaxError(`A start is written like ${p.y}(0) = 3.`, HOW);
  const [, at, want] = p.start[0];
  const [x0, y] = [evalf(at), evalf(want)];
  return { p, f, x0, y, h: (evalf(end) - x0) / n, n };
}

/** Which of the lines 0 to n are in the table: all of them, or eleven. */
export const shownRows = (n) =>
  new Set(n <= MAX_ROWS ? Array.from({ length: n + 1 }, (_, k) => k) : Array.from({ length: 11 }, (_, k) => Math.floor((2 * k * n + 10) / 20)));

/** Small straight steps along the slopes, with a table. */
export function euler(...trees) {
  const { p, f, x0, y: first, h, n } = opening(...trees);
  let y = first;
  const run = compileReal(f);
  const [rows, show] = [[], shownRows(n)];
  for (let k = 0; k <= n; k += 1) {
    const x = x0 + k * h;
    if (!(Math.abs(y) <= 1e300)) throw new MathConvergenceError('The steps run away to infinity before the end.');
    const slope = k < n ? run({ [p.x]: x, [p.y]: y }) : 0;
    if (show.has(k)) rows.push([decimal(x, 8), decimal(y, 8), ...(k < n ? [decimal(slope, 8), decimal(slope * h, 8)] : ['', ''])]);
    if (k < n) y += slope * h;
  }
  const wide = decimal(h, 8);
  const steps = [
    [`The slope at any point is ${say(f)}. ${n === 1 ? 'One step is' : `${n} steps, each`} ${wide} wide.`, eq(sym('h'), numberTree(wide))],
    [`In each step, go along the slope at the start of the step: new ${p.y} = ${p.y} + h * slope.`, null],
  ];
  const note = 'This is close to the real value, not equal to it. More steps bring it closer.';
  return [Number(decimal(y, 8)), steps, note, { head: [p.x, p.y, 'slope', 'step up'], rows }];
}

/** Where y stays the same forever, and whether it comes back when you push it a bit. */
export function rests(...trees) {
  const p = read(trees, 1);
  const { x, y } = p;
  const f = byItself(p);
  if (has(f, x)) throw new MathUnsolvedError(`The slope depends on ${x}, so ${y} can't rest. This needs an equation such as y' = y*(1 - y).`);
  if (letters(f).some((n) => n !== y)) throw new MathSyntaxError(`Only ${y} can be on the right side.`);
  const s = solve(f, ZERO, y);
  if (s.everything || s.periodic) throw new MathUnsolvedError('There are places of rest without end.');
  const steps = [[`${y} rests where its slope is 0.`, eq(f, ZERO)]];
  const valueOf = (v) => (v instanceof Expr ? evalf(v) : v);
  const places = sortBy([...s.exact.filter((e) => !has(e, '#i')), ...s.rounded], (v) => [valueOf(v)]);
  if (!places.length) return ['no solution', steps, `${y}' is never 0, so nothing rests.`, null];
  const at = places.map(valueOf);
  const run = compileReal(f);
  const tests = [at[0] - 1, ...at.slice(1).map((v, k) => (at[k] + v) / 2), at.at(-1) + 1];
  const signs = tests.map((v) => {
    try {
      return Math.sign(run({ [y]: v })) || 0;
    } catch (err) {
      onlyThese(err, MathError);
      return 0;
    }
  });
  const said = places.map((v) => (v instanceof Expr ? say(v) : decimal(v)));
  const way = { 1: 'climbs', '-1': 'falls', 0: 'has no slope' };
  const names = said.map((_, k) =>
    signs[k] === 1 && signs[k + 1] === -1 ? 'stable' : signs[k] === -1 && signs[k + 1] === 1 ? 'unstable' : 'stable from one side',
  );
  const rows = signs.flatMap((sign, k) => {
    const where = k === 0 ? `below ${said[0]}` : k === said.length ? `above ${said.at(-1)}` : `between ${said[k - 1]} and ${said[k]}`;
    return [[where, way[sign]], ...(k < said.length ? [[`${y} = ${said[k]}`, `rests, ${names[k]}`]] : [])];
  });
  steps.push([`Look at the sign of ${y}' between these places. Where ${y} comes back from both sides, the rest is stable.`, null]);
  const value = places.map((v) => ['rel', '=', ['sym', y], v instanceof Expr ? treeOf(v) : numberTree(decimal(v))]);
  const note = `${said.map((v, k) => `${y} = ${v} is ${names[k]}`).join('; ')}.`;
  return [joined('or', value), steps, note, { head: [y, 'what happens'], rows }];
}
