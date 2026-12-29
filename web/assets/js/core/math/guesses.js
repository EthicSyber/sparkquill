/**
 * Solving step by step: from a guess to a better one, for one equation, for
 * several, and for large systems. Mirrors src/sparkquill/mathkit/guesses.py.
 * Every tool gives back a value, steps, a note and a table. Every step works
 * with about 40 digits, so the last digits that are shown are right, and the
 * same on every machine.
 */
import { MathConvergenceError, MathDomainError, MathLimitError, MathShapeError } from '../errors.js';
import { coefficients, numberTree, simplify } from './algebra.js';
import { diff } from './calculus.js';
import { add, letters, mul, num, power, sym, treeOf } from './expr.js';
import * as pr from './precise.js';
import { Q } from './rational.js';
import { figuresOf, many, short } from './rounding.js';
import { toText } from './syntax.js';

const KEPT = 40; // a value keeps so many digits from one step to the next
const SHOWN = 10; // and so many are shown
const MOST = 60; // steps
const MOST_PARTS = 100;
const MOST_LETTERS = 8;
const [Q0, Q1, Q2] = [0n, 1n, 2n].map((n) => new Q(n));
const SETTLED = pr.ten(-20);
const FAR = pr.ten(9);
const by = (a, b) => new Q(BigInt(a), BigInt(b));

const say = (e) => toText(treeOf(e));
const show = (v) => short(v, SHOWN);
const value = (v) => numberTree(figuresOf(v, 12));
/** The size of an error. */
const small = (v) => short(v, 3);
const keep = (v) => pr.nearest(v, KEPT);
const larger = (a, b) => (a.cmp(b) >= 0 ? a : b);
const largest = (vs) => vs.map((v) => v.abs()).reduce(larger);
const total = (vs) => vs.reduce((a, b) => a.add(b), Q0);

function letterOf(e) {
  const names = letters(e);
  if (names.length !== 1) throw new MathDomainError('This needs an equation with one letter.', { hint: 'An example: x^3 + x - 1.' });
  return names[0];
}

function ruleOf(e) {
  const x = letterOf(e);
  return [x, (v) => keep(pr.fine(e, { [x]: v }))];
}

function stepsOf(times) {
  if (!(times >= 1 && times <= MOST)) throw new MathLimitError(`The number of steps has to be from 1 to ${MOST}.`);
  return times;
}

function place(e) {
  if (letters(e).length) throw new MathDomainError('The start has to be a number.');
  return pr.fine(e);
}

const near = (a, b) =>
  a
    .sub(b)
    .abs()
    .cmp(SETTLED.mul(larger(Q1, b.abs()))) <= 0;
const lost = (k) => new MathConvergenceError(`Step ${k} leads to a place where the function has no value.`, { hint: 'Start at another place.' });
const away = () => new MathConvergenceError('The steps run away without end.', { hint: 'Start closer to the solution, or take another way.' });

/** The value at a place that a step led to. */
function at(f, v, k) {
  try {
    return f(v);
  } catch (e) {
    if (e instanceof MathDomainError) throw lost(k);
    if (e instanceof MathLimitError) throw away();
    throw e;
  }
}

const inOrder = (a, b) => {
  if (a.cmp(b) >= 0) throw new MathDomainError('The first end has to be smaller than the second one.');
};

function endsOf(f, low, high) {
  const [a, b] = [place(low), place(high)];
  inOrder(a, b);
  const [left, right] = [f(a), f(b)];
  if (left.mul(right).n > 0n) {
    throw new MathDomainError(`The values at both ends have the same sign: ${small(left)} and ${small(right)}.`, {
      hint: 'Look for two places with different signs. signchanges finds them.',
    });
  }
  return [a, b, left, right];
}

const done = (settled) => (settled ? 'The places have settled, so this is a zero.' : 'The places still move a little. Take more steps to get closer.');
const tableOf = (head, rows) => (rows.length ? { head, rows } : null);

// Parts of the formulas in the steps.
const [A, B, C] = ['a', 'b', 'c'].map((name) => ['sym', name]);
const f = (x) => ['call', 'f', x];
const minus = (a, b) => ['add', a, ['neg', b]];

// --- where to look ---------------------------------------------------------------------

/** A table of values, and the places where the sign changes. */
export function signChanges(e, low, high, parts = 10) {
  const [x, rule] = ruleOf(e);
  const [a, b] = [place(low), place(high)];
  inOrder(a, b);
  if (!(parts >= 1 && parts <= MOST_PARTS)) throw new MathLimitError(`The number of parts has to be from 1 to ${MOST_PARTS}.`);
  const [rows, found] = [[], []];
  let before = null;
  for (let k = 0; k <= parts; k += 1) {
    const here = a.add(b.sub(a).mul(by(k, parts)));
    let y;
    try {
      y = rule(here);
    } catch (error) {
      if (!(error instanceof MathDomainError)) throw error;
      rows.push([show(here), 'no value', '']);
      before = null;
      continue;
    }
    rows.push([show(here), small(y), y.n ? (y.n > 0n ? '+' : '-') : '0']);
    if (!y.n) found.push(`at ${show(here)}`);
    else if (before && before[1].mul(y).n < 0n) found.push(`between ${show(before[0])} and ${show(here)}`);
    before = [here, y];
  }
  const words = `Work out the value at ${many(parts + 1, 'place')}, and look for a change of the sign. In between, a curve without a jump has to cross the axis.`;
  const note = found.length
    ? `There's a zero ${found.slice(0, -1).join(', ')}${found.length > 1 ? ' and ' : ''}${found.at(-1)}. A pole changes the sign, too, so check that there's no jump.`
    : 'The sign never changes here. There can still be two zeros close together, or one that only touches the axis.';
  return [num(found.length), [[words, null]], note, { head: [x, 'Value', 'Sign'], rows }];
}

/** How often an interval has to be cut in half until it's small enough. */
export function cuts(low, high, room) {
  const width = place(high).sub(place(low));
  const wanted = place(room);
  if (width.n <= 0n || wanted.n <= 0n) {
    throw new MathDomainError('This needs two ends, and a length above 0.', { hint: 'An example: cuts(1, 2, 0.001).' });
  }
  let [n, now] = [0, width];
  while (now.cmp(wanted) > 0) {
    [n, now] = [n + 1, now.div(Q2)];
    if (n > 1000) throw new MathLimitError("That's more than 1000 cuts.");
  }
  const long = short(width, 6);
  const steps = [[`The interval is ${long} long. After n cuts, it's ${long}/2^n.`, null]];
  if (n) steps.push([`${long}/2^${n - 1} = ${short(now.mul(Q2), 4)} is still too long, and ${long}/2^${n} = ${short(now, 4)} isn't.`, null]);
  return [num(n), steps, n > 9 ? 'Ten cuts make it about 1000 times shorter.' : '', null];
}

// --- zeros between two ends --------------------------------------------------------------

/** Not in the middle, but where the line between the two ends meets the axis. */
export function falsePosition(e, low, high, times = 10) {
  const [, rule] = ruleOf(e);
  let [a, b, left, right] = endsOf(rule, low, high);
  const rows = [];
  let settled = !left.n || !right.n;
  let here = left.n ? b : a;
  for (let k = 0; !settled && k < stepsOf(times); k += 1) {
    const next = keep(a.mul(right).sub(b.mul(left)).div(right.sub(left)));
    const y = at(rule, next, k + 1);
    rows.push([String(k + 1), show(a), show(b), show(next), small(y)]);
    settled = (k > 0 && near(next, here)) || !y.n;
    here = next;
    if (left.mul(y).n < 0n) [b, right] = [next, y];
    else [a, left] = [next, y];
  }
  const steps = [
    [
      'Draw a line between the two ends of the curve. Where it meets the axis is the next cut:',
      ['div', minus(['mul', A, f(B)], ['mul', B, f(A)]), minus(f(B), f(A))],
    ],
    ['Keep the part where the sign changes.', null],
  ];
  return [value(here), steps, done(settled), tableOf(['Step', 'a', 'b', 'Next', 'Value'], rows)];
}

const slopeOf = (e, x) => {
  const d = simplify(diff(e, x));
  return (v) => keep(pr.fine(d, { [x]: v }));
};

const ifKnown = (work, otherwise) => {
  try {
    return work();
  } catch (e) {
    if (e instanceof MathDomainError || e instanceof MathLimitError) return otherwise;
    throw e;
  }
};

/** Newton's method, with two ends that it can't leave. */
export function safeNewton(e, low, high, times = 20) {
  const [x, rule] = ruleOf(e);
  const slope = slopeOf(e, x);
  let [a, b, left, right] = endsOf(rule, low, high);
  const middle = () => a.add(b).div(Q2);
  const rows = [];
  let settled = !left.n || !right.n;
  let here = !left.n ? a : !right.n ? b : middle();
  let [last, older] = [b.sub(a), b.sub(a)];
  for (let k = 0; !settled && k < stepsOf(times); k += 1) {
    const y = at(rule, here, k + 1);
    if (!y.n) {
      rows.push([String(k + 1), show(here), '0', 'done', show(here)]);
      settled = true;
      break;
    }
    if (left.mul(y).n < 0n) b = here;
    else [a, left] = [here, y];
    const m = ifKnown(() => slope(here), Q0);
    let next = m.n ? keep(here.sub(y.div(m))) : a;
    const inside = a.cmp(next) < 0 && next.cmp(b) < 0 && next.sub(here).abs().mul(Q2).cmp(older) <= 0;
    if (!inside) next = middle();
    rows.push([String(k + 1), show(here), small(y), inside ? 'tangent' : 'cut in half', show(next)]);
    [older, last] = [last, next.sub(here).abs()];
    settled = near(next, here);
    here = next;
  }
  const steps = [
    ["Go down the tangent, as in Newton's method. If that leads out of the interval, or if the steps hardly get shorter, cut it in half instead.", null],
    ["After each step, keep the part where the sign changes. So the zero can't get lost.", null],
  ];
  return [value(here), steps, done(settled), tableOf(['Step', x, 'Value', 'Way', 'Next'], rows)];
}

/** Newton's method without a derivative: the line through the last two points. */
export function secant(e, first, second, times = 10) {
  const [, rule] = ruleOf(e);
  let [before, here] = [place(first), place(second)];
  if (before.eq(here)) throw new MathDomainError('This needs two different places to start.');
  let [old, y] = [rule(before), rule(here)];
  const rows = [];
  let settled = !y.n;
  for (let k = 0; !settled && k < stepsOf(times); k += 1) {
    if (y.eq(old)) {
      throw new MathConvergenceError('The line through the two points is level, so it never meets the axis.', { hint: 'Start at other places.' });
    }
    const next = keep(here.sub(y.mul(here.sub(before)).div(y.sub(old))));
    if (next.abs().cmp(FAR) > 0) throw away();
    const now = at(rule, next, k + 1);
    rows.push([String(k + 1), show(before), show(here), show(next), small(now)]);
    [before, old, here, y] = [here, y, next, now];
    settled = !y.n || near(here, before);
  }
  const steps = [
    [
      'Take the line through the last two points instead of the tangent, and go to where it meets the axis:',
      minus(B, ['div', ['mul', f(B), minus(B, A)], minus(f(B), f(A))]),
    ],
  ];
  return [value(here), steps, done(settled), tableOf(['Step', 'a', 'b', 'Next', 'Value'], rows)];
}

// --- round and round ---------------------------------------------------------------------

/** Put a number in, take what comes out, and put that in again. */
export function fixedPoint(g, start, times = 20) {
  const [x, rule] = ruleOf(g);
  const [rows, gaps] = [[], []];
  let [here, settled] = [place(start), false];
  for (let k = 0; !settled && k < stepsOf(times); k += 1) {
    const next = at(rule, here, k + 1);
    if (next.abs().cmp(FAR) > 0) {
      throw new MathConvergenceError('The numbers run away without end.', {
        hint: 'Write the equation in another way, with x on its own on one side.',
      });
    }
    gaps.push(next.sub(here).abs());
    rows.push([String(k + 1), show(here), show(next), small(gaps.at(-1))]);
    settled = near(next, here);
    here = next;
  }
  const closer = gaps.length > 1 && gaps.at(-1).cmp(gaps.at(-2)) < 0;
  let note = "It isn't getting closer.";
  if (settled) note = 'It has settled: what goes in comes out again.';
  else if (closer) note = "It gets closer, but it's still moving. Take more steps.";
  if (settled || (closer && gaps.at(-1).cmp(by(1, 1000).mul(larger(Q1, here.abs()))) <= 0)) {
    const m = ifKnown(() => slopeOf(g, x)(here).abs(), Q0);
    if (m.cmp(SETTLED) > 0) note += ` Each step leaves about ${small(m)} of the error.`;
  }
  return [value(here), [[`Put in ${x}, and take what comes out as the next ${x}:`, treeOf(g)]], note, { head: ['Step', x, 'Comes out', 'Change'], rows }];
}

/** Whether going round and round gets closer: that depends on the slope. */
export function settles(g, where) {
  const [x, rule] = ruleOf(g);
  const v = place(where);
  const d = simplify(diff(g, x));
  const m = keep(pr.fine(d, { [x]: v }));
  const steps = [
    ['The slope says what happens to a small error:', treeOf(d)],
    [`At ${x} = ${short(v, 6)}, that's ${small(m)}.`, null],
  ];
  const size = m.abs();
  const side = size.cmp(Q1);
  let note;
  if (side < 0) {
    note = m.n ? `That's between -1 and 1, so it settles. Each step leaves about ${small(size)} of the error.` : 'The slope is 0, so it settles very fast.';
    if (m.n < 0n) note += ' The error changes its sign each time.';
  } else if (!side) note = "That's exactly on the edge, so the slope alone doesn't tell.";
  else note = `That's outside of -1 and 1. Each step makes the error about ${small(size)} times as large, so it runs away.`;
  const out = rule(v);
  if (
    out
      .sub(v)
      .abs()
      .cmp(by(1, 100).mul(larger(Q1, v.abs()))) > 0
  )
    note += ` But ${short(v, 6)} isn't a fixed point: ${show(out)} comes out.`;
  return [['word', side < 0 ? 'yes' : 'no'], steps, note, null];
}

// --- how fast ----------------------------------------------------------------------------

/** Aitken's trick: three numbers in a row show where they're going. */
export function speedUp(values) {
  const vs = values.map(place);
  if (vs.length < 3 || vs.length > MOST) {
    throw new MathShapeError('This needs at least three numbers in a row.', { hint: 'An example: speedup([1, 0.5, 0.75]).' });
  }
  const rows = vs.map((v, k) => [String(k + 1), show(v), '']);
  let out = null;
  for (let k = 2; k < vs.length; k += 1) {
    const [a, b, c] = vs.slice(k - 2, k + 1);
    const low = c.sub(b.mul(Q2)).add(a);
    if (low.n) out = keep(a.sub(b.sub(a).mul(b.sub(a)).div(low)));
    else if (b.eq(c)) out = c;
    else continue;
    rows[k][2] = show(out);
  }
  if (!out) throw new MathDomainError("These numbers go on in equal steps, so they're not getting closer to anything.");
  const goal = minus(A, ['div', ['pow', ['group', '(', ')', minus(B, A)], ['num', '2']], ['add', C, ['neg', ['mul', ['num', '2'], B]], A]]);
  const steps = [['If each step leaves the same part of the error, three numbers in a row are enough to find the goal:', goal]];
  return [value(out), steps, '', { head: ['Step', 'Number', 'Guess of the goal'], rows }];
}

function paceNote(p, q) {
  const about = (wanted, room) => p.sub(wanted).abs().cmp(room) <= 0;
  if (q.cmp(Q1) >= 0) return "The numbers aren't getting closer.";
  if (about(Q2, by(1, 4))) return 'The order is about 2: each step doubles the number of good digits.';
  if (about(Q1, by(3, 20))) return `The order is about 1: each step leaves about ${small(q)} of the error.`;
  return p.cmp(by(5, 4)) > 0 && p.cmp(by(7, 4)) < 0 ? 'The order is about 1.6, as with the secant method.' : '';
}

/** How fast numbers get closer to their goal. */
export function pace(values, goal) {
  const end = place(goal);
  const gaps = values.map((v) => place(v).sub(end).abs());
  while (gaps.length && !gaps.at(-1).n) gaps.pop();
  if (gaps.length < 3 || gaps.length > MOST || gaps.some((v) => !v.n)) {
    throw new MathShapeError("This needs at least three numbers that aren't there yet.", {
      hint: 'An example: pace([1.5, 1.41667, 1.4142157], sqrt(2)).',
    });
  }
  const rows = [['1', small(gaps[0]), '', '']];
  let [p, q] = [Q0, Q0];
  for (let k = 1; k < gaps.length; k += 1) {
    q = gaps[k].div(gaps[k - 1]);
    let text = '';
    if (k > 1) {
      const before = gaps[k - 1].div(gaps[k - 2]);
      if (before.eq(Q1)) throw new MathDomainError("Two of these numbers are equally far away, so there's no pace.");
      p = q.eq(Q1) ? Q0 : pr.ln(q).div(pr.ln(before));
      text = short(p, 3);
    }
    rows.push([String(k + 1), small(gaps[k]), small(q), text]);
  }
  const steps = [
    ['Look at the errors, and divide each one by the one before.', null],
    ['The order is the logarithm of the last quotient, divided by the logarithm of the one before.', null],
  ];
  return [numberTree(figuresOf(p, 3)), steps, paceNote(p, q), { head: ['Step', 'Error', 'Error ÷ the one before', 'Order'], rows }];
}

// --- polynomials -------------------------------------------------------------------------

/** A polynomial, divided by x minus one of its zeros. What's left has all the other ones. */
export function deflate(e, zero) {
  const x = letterOf(e);
  const cs = coefficients(e, x);
  if (!cs || cs.length < 2) {
    throw new MathDomainError('This needs a polynomial with one letter.', { hint: 'An example: deflate(x^3 - 6x^2 + 11x - 6, 1).' });
  }
  if (cs.length > 41) throw new MathLimitError('This works up to the power 40.');
  if (letters(zero).length) throw new MathDomainError('The zero has to be a number.');
  const [sums, rows] = [[], []];
  for (const c of [...cs].reverse()) {
    const times = sums.length ? simplify(mul(sums.at(-1), zero)) : null;
    sums.push(times ? simplify(add(times, c)) : c);
    rows.push([say(c), times ? say(times) : '', say(sums.at(-1))]);
  }
  const rest = sums.pop();
  const n = sums.length - 1;
  const out = add(...sums.map((c, k) => mul(c, power(sym(x), num(n - k)))));
  const name = say(zero);
  const steps = [[`Work out the value at ${name} in Horner's way. The sums on the way are the coefficients of what's left.`, null]];
  const note =
    pr.fine(rest).abs().cmp(pr.ten(-30)) < 0
      ? `The last sum is 0, so ${name} is a zero. The other zeros of the polynomial are the zeros of this one.`
      : `The last sum is ${say(rest)}, and not 0. So ${name} isn't a zero, and that's the rest of the division.`;
  return [simplify(out), steps, note, { head: ['Coefficient', `Times ${name}`, 'Sum'], rows }];
}

// --- several equations -------------------------------------------------------------------

/** A small system, with the right side in the last column. */
function solveRows(rows) {
  const n = rows.length;
  const m = rows.map((r) => [...r]);
  for (let i = 0; i < n; i += 1) {
    let p = i;
    for (let r = i + 1; r < n; r += 1) if (m[r][i].abs().cmp(m[p][i].abs()) > 0) p = r;
    if (!m[p][i].n) return null;
    [m[i], m[p]] = [m[p], m[i]];
    for (let r = 0; r < n; r += 1) {
      if (r === i || !m[r][i].n) continue;
      const k = m[r][i].div(m[i][i]);
      m[r] = m[r].map((v, c) => keep(v.sub(k.mul(m[i][c]))));
    }
  }
  return m.map((r, i) => keep(r[n].div(r[i])));
}

const spot = (vs) => ['group', '(', ')', ...vs.map(value)];

/** Newton's method for several equations: tangent planes instead of a tangent. */
export function newtonSystem(es, start, times = 8) {
  const names = [...new Set(es.flatMap((e) => letters(e)))].sort();
  if (es.length !== names.length || start.length !== names.length || names.length < 2 || names.length > 4) {
    throw new MathShapeError('This needs as many equations as letters, two to four of them, and a start with a number for each letter.', {
      hint: 'An example: newtonsystem((x^2 + y^2 - 4, x*y - 1), (2, 0.5)).',
    });
  }
  const slopes = es.map((e) => names.map((x) => simplify(diff(e, x))));
  let [p, settled] = [start.map(place), false];
  const rows = [];
  for (let k = 0; !settled && k < stepsOf(times); k += 1) {
    const known = Object.fromEntries(names.map((x, i) => [x, p[i]]));
    const valueOf = (e) => at((v) => keep(pr.fine(e, v)), known, k);
    const values = es.map(valueOf);
    rows.push([String(k), ...p.map(show), small(largest(values))]);
    if (values.every((v) => !v.n)) {
      settled = true;
      break;
    }
    const way = solveRows(slopes.map((row, i) => [...row.map(valueOf), values[i].neg()]));
    if (!way) throw new MathConvergenceError("The planes that touch here don't meet in one point.", { hint: 'Start at another place.' });
    const next = p.map((v, i) => keep(v.add(way[i])));
    if (largest(next).cmp(FAR) > 0) throw away();
    settled = next.every((v, i) => near(v, p[i]));
    p = next;
    if (settled) rows.push([String(k + 1), ...p.map(show), 'about 0']);
  }
  const steps = [
    ['Near a point, each equation is almost a plane. Its slopes are the derivatives, one for each letter:', null],
    ...es.map((e, i) => [`${say(e)}: ${slopes[i].map(say).join(', ')}`, null]),
    ["Solve the system of the planes. That's the way to the next point.", null],
  ];
  const note = settled ? 'The point has settled, so all the equations are true there.' : 'The point still moves a little. Take more steps.';
  return [spot(p), steps, note, { head: ['Step', ...names, 'Largest value'], rows }];
}

function systemOf(m, b) {
  const n = m.length;
  if (n < 2 || n > MOST_LETTERS || m.some((r) => r.length !== n) || b.length !== n) {
    throw new MathShapeError(`This needs a square matrix with 2 to ${MOST_LETTERS} rows, and a number for each row.`, {
      hint: 'An example: jacobi([[4, 1], [1, 3]], [9, 5]).',
    });
  }
  if ([...m, b].some((r) => r.some((e) => letters(e).length))) throw new MathDomainError('This needs numbers, not letters.');
  const a = m.map((r) => r.map((e) => pr.fine(e)));
  if (a.some((r, i) => !r[i].n)) {
    throw new MathDomainError("There's a 0 on the diagonal, so one row can't be solved for its own letter.", { hint: 'Swap two rows.' });
  }
  return [a, b.map((e) => pr.fine(e))];
}

/** The number on the diagonal and all the others in its row together, for each row. */
const strengths = (a) => a.map((r, i) => [r[i].abs(), total(r.filter((_, k) => k !== i).map((v) => v.abs()))]);
const isStrong = ([own, others]) => own.cmp(others) > 0;

function rounds(m, b, times, atOnce) {
  const [a, right] = systemOf(m, b);
  const n = a.length;
  const v = Array(n).fill(Q0);
  const rows = [['0', ...Array(n).fill('0')]];
  let [settled, before, runs] = [false, null, false];
  for (let k = 0; !settled && k < stepsOf(times); k += 1) {
    const old = [...v];
    for (let i = 0; i < n; i += 1) {
      const use = atOnce ? old : v;
      const others = total(a[i].map((c, j) => (j === i ? Q0 : c.mul(use[j]))));
      v[i] = keep(right[i].sub(others).div(a[i][i]));
    }
    if (largest(v).cmp(FAR) > 0) {
      throw new MathConvergenceError('The numbers run away without end.', {
        hint: 'Swap the rows so that the largest number of each row is on the diagonal.',
      });
    }
    rows.push([String(k + 1), ...v.map(show)]);
    const gap = largest(v.map((p, i) => p.sub(old[i])));
    runs = before !== null && gap.cmp(before) >= 0;
    before = gap;
    settled = v.every((p, i) => near(p, old[i]));
  }
  const steps = [
    'Solve each row for its own letter, the one on the diagonal.',
    atOnce
      ? 'Start with zeros. Put the old numbers into every row, and only then take over the new ones.'
      : 'Start with zeros. Go through the rows, and use each new number at once.',
  ];
  let note = 'The numbers still move a little. Take more steps.';
  if (settled) note = 'The numbers have settled.';
  else if (runs) note = "The numbers don't get any closer.";
  if (strengths(a).every(isStrong)) note += ' In each row, the number on the diagonal is larger than all the others together, so this always works.';
  return [spot(v), steps.map((line) => [line, null]), note, { head: ['Round', ...v.map((_, k) => `x${k + 1}`)], rows }];
}

/** A linear system, round by round, with the numbers of the round before. */
export const jacobi = (m, b, times = 10) => rounds(m, b, times, true);

/** The same, but each new number is used at once. */
export const seidel = (m, b, times = 10) => rounds(m, b, times, false);

/** Whether the number on the diagonal is larger than the rest of its row, in each row. */
export function dominant(m) {
  const [a] = systemOf(
    m,
    m.map(() => num(0)),
  );
  const sizes = strengths(a);
  const good = sizes.every(isStrong);
  const rows = sizes.map((pair, k) => [String(k + 1), ...pair.map(show), isStrong(pair) ? 'yes' : 'no']);
  const step = 'In each row, compare the size of the number on the diagonal with the sizes of all the others together.';
  const note = good ? 'So jacobi and seidel settle, wherever they start.' : 'So nobody promises that jacobi and seidel settle. They still may.';
  return [['word', good ? 'yes' : 'no'], [[step, null]], note, { head: ['Row', 'Diagonal', 'The others together', 'Larger?'], rows }];
}
