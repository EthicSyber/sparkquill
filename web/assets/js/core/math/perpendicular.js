/**
 * Lengths and right angles: straight bases, the nearest point of a space, and
 * the best answer when there's no exact one. Mirrors
 * src/sparkquill/mathkit/perpendicular.py. Every function that is exported
 * gives back [value, steps, note].
 */
import { MathDomainError, MathShapeError, MathSyntaxError, MathUnsolvedError } from '../errors.js';
import { simplify } from './algebra.js';
import { Expr, ONE, ZERO, add, div, isZero, mul, num, power, sub, sym, treeOf } from './expr.js';
import * as mx from './matrix.js';
import { count, onlyNumbers, row, say, table, together, weights } from './spans.js';

const is = (name, thing) => ['rel', '=', ['sym', name], thing];
const less = (v, c, w) => v.map((a, i) => mx.tidy(sub(a, mul(c, w[i]))));
const ALL_ZERO = "They're all zero, so their span is only the zero vector.";

/** Perpendicular vectors with the same span, the steps, and the places of the vectors that brought in something new. */
function straight(vs) {
  const [out, steps, kept] = [[], [], []];
  vs.forEach((v, k) => {
    let rest = [...v];
    const words = [];
    out.forEach((w, n) => {
      const c = mx.tidy(div(mx.dot(v, w), mx.dot(w, w)));
      if (isZero(c)) return;
      rest = less(rest, c, w);
      words.push(`${say(c)} times straight vector ${n + 1}`);
    });
    if (rest.every(isZero)) {
      steps.push([`Nothing is left of vector ${k + 1}, so it's not needed.`, null]);
      return;
    }
    out.push(rest);
    kept.push(k);
    const away = `Take away from vector ${k + 1} what points along the ones before it: ${words.join(' and ')}.`;
    steps.push([words.length ? away : `Vector ${k + 1} stays as it is.`, row(rest)]);
  });
  return [out, steps, kept];
}

function given(list) {
  const vs = together(list);
  onlyNumbers(...vs);
  return vs;
}

/** A basis with right angles for the same span, without roots. */
export function straighten(list) {
  const vs = given(list);
  const [out, steps] = straight(vs);
  if (!out.length) return [[], steps, ALL_ZERO];
  return [out, steps, out.length === vs.length ? '' : `${count(vs.length - out.length, 'vector')} left out, because of the others.`];
}

function unit(v) {
  const size = mx.norm(v);
  return v.map((e) => mx.tidy(div(e, size)));
}

/** The same, and every vector has the length 1. */
export function orthonormal(list) {
  const [ways, steps] = straight(given(list));
  const out = ways.map(unit);
  return out.length ? [out, [...steps, ['Divide each one by its length.', table(out)]], ''] : [out, steps, ALL_ZERO];
}

/** A basis of everything that's perpendicular to all of them. */
export function perp(list) {
  const vs = given(list);
  const out = mx.nullspace(vs);
  const steps = [
    ['Write the vectors as rows. A vector is perpendicular to all of them if this matrix sends it to zero.', table(vs)],
    ['This is the reduced form.', table(mx.rref(vs)[0])],
  ];
  if (!out.length) return [out, steps, 'Only the zero vector is perpendicular to all of them.'];
  return [out, [...steps, ['Set one free letter to 1 and the others to 0, and read off the rest.', table(out)]], ''];
}

/** The point of the span that's nearest to v, what's left, and the parts along each direction. */
function drop(v, ways) {
  const parts = ways.map((w) => w.map((e) => mx.tidy(mul(div(mx.dot(v, w), mx.dot(w, w)), e))));
  const near = parts.length ? v.map((_, i) => mx.tidy(add(...parts.map((p) => p[i])))) : v.map(() => ZERO);
  return [near, less(v, ONE, near), parts];
}

/** The nearest point to v in the span of the vectors. */
export function onto(vector, list) {
  const [v, vs] = [mx.vector(vector), given(list)];
  mx.sameLength(v, vs[0]);
  onlyNumbers(v);
  const [ways, start] = straight(vs);
  const [near, rest, parts] = drop(v, ways);
  const steps = vs.length > 1 ? [...start] : [];
  if (parts.length > 1) steps.push(['Find the shadow on each of these directions.', ['seq', ...parts.map(row)]], ['Add the shadows.', row(near)]);
  else steps.push(['Multiply the direction by the dot product with it, divided by the square of its length.', row(near)]);
  if (rest.every(isZero)) return [near, steps, 'The vector is in the span already.'];
  return [near, [...steps, ["This is what's left. It's perpendicular to the span.", row(rest)]], `The distance is ${say(mx.norm(rest))}.`];
}

/** The matrix that drops every vector straight onto the span. */
export function projector(list) {
  const vs = given(list);
  const [ways, start] = straight(vs);
  if (!ways.length) throw new MathDomainError("They're all zero, so there's nothing to drop onto.");
  const one = ways.map((w) => w.map((a) => w.map((b) => mx.tidy(div(mul(a, b), mx.dot(w, w))))));
  const out = one[0].map((r, i) => r.map((_, j) => mx.tidy(add(...one.map((m) => m[i][j])))));
  const steps = vs.length > 1 ? [...start] : [];
  steps.push(['For each direction, multiply each number by each one, and divide by the square of the length.', ['seq', ...one.map(table)]]);
  if (one.length > 1) steps.push(['Add these matrices.', table(out)]);
  return [out, steps, ''];
}

/** The matrix that mirrors in the plane perpendicular to v. */
export function flip(vector) {
  const v = mx.vector(vector);
  const size = mx.dot(v, v);
  if (isZero(size)) throw new MathDomainError('The zero vector has no direction.');
  const each = v.map((a) => v.map((b) => mx.tidy(div(mul(a, b), size))));
  const out = each.map((r, i) => r.map((e, j) => mx.tidy(sub(i === j ? ONE : ZERO, mul(num(2), e)))));
  const steps = [
    ['This matrix drops everything onto the line along the vector.', table(each)],
    ['Take that away twice: the identity less 2 times this matrix.', table(out)],
  ];
  return [out, steps, ''];
}

/** A matrix as one with perpendicular columns of length 1, times a triangle. */
export function qr(matrix) {
  const m = mx.check(matrix);
  onlyNumbers(...m);
  const columns = together(mx.transpose(m));
  const [ways, middle, kept] = straight(columns);
  if (kept.length < columns.length) {
    const hint = "Leave out the columns that aren't needed. basis finds them.";
    throw new MathUnsolvedError("The columns depend on each other, so there's no R with a way back.", { hint });
  }
  const units = ways.map(unit);
  const r = units.map((u, i) => columns.map((c, j) => (i <= j ? mx.dot(u, c) : ZERO)));
  const q = mx.transpose(units);
  const steps = [
    ['Make the columns perpendicular, one after the other.', null],
    ...middle,
    ['Divide each one by its length. These are the columns of Q.', is('Q', table(q))],
    ['R holds the dot products of the columns of Q with the columns of the matrix.', is('R', table(r))],
  ];
  return [[q, r], steps, 'Q times R is the matrix.'];
}

function system(matrix, vector) {
  const [m, v] = [mx.check(matrix), mx.vector(vector)];
  if (v.length !== m.length) {
    throw new MathShapeError(`The matrix has ${count(m.length, 'row')}, so the right side needs ${count(m.length, 'number')} and not ${v.length}.`);
  }
  onlyNumbers(v, ...m);
  return [m, v];
}

const apply = (m, v) => m.map((r) => mx.dot(r, v));

/** How far the best answer is off. */
function gap(m, x, v) {
  const rest = less(v, ONE, apply(m, x));
  return rest.every(isZero) ? 'This answer is exact.' : `There's no exact answer. The best one is off by ${say(mx.norm(rest))}.`;
}

/** The equations for the smallest error, with their steps. */
function normal(m, v) {
  const flat = mx.transpose(m);
  const [square, right] = [mx.matMul(flat, m), apply(flat, v)];
  const steps = [
    ['Multiply the matrix from the left by its transpose.', table(square)],
    ['Do the same with the right side.', row(right)],
  ];
  return [square, right, steps];
}

/** The x that brings m*x as close to v as possible. */
export function leastSquares(matrix, vector) {
  const [m, v] = system(matrix, vector);
  const [square, right, steps] = normal(m, v);
  if (mx.rref(square)[1].length < square.length) {
    const hint = 'shortest finds the shortest one of them.';
    throw new MathUnsolvedError('The columns depend on each other, so many answers are equally good.', { hint });
  }
  const x = weights(right, square)[0];
  return [x, [...steps, ['Solve this system. It has exactly one solution.', row(x)]], gap(m, x, v)];
}

/** The shortest one of all the best answers. */
export function shortest(matrix, vector) {
  const [m, v] = system(matrix, vector);
  const [square, right, steps] = normal(m, v);
  const one = weights(right, square)[0];
  const ways = straight(m)[0];
  const x = drop(one, ways)[0];
  const lost = m[0].length > ways.length;
  steps.push(['Find one solution of this system.', row(one)]);
  const why = 'Drop it onto the span of the rows. What gets lost changes nothing, and it would only make the answer longer.';
  if (lost) steps.push([why, row(x)]);
  return [x, steps, gap(m, x, v) + (lost ? '' : " It's the only best one.")];
}

const FIT = 'Write polyfit(2, [0, 1], [1, 2], [2, 5], [3, 9]).';

function degree(n) {
  const k = n instanceof Expr && n.kind === 'n' ? n.args[0] : null;
  if (k === null || k.d !== 1n || k.n < 0n || k.n > 6n) throw new MathSyntaxError('The degree is a whole number from 0 to 6.', { hint: FIT });
  return Number(k.n);
}

/** The polynomial of this degree with the smallest squares of the gaps. */
export function polyfit(top, list) {
  const n = degree(top);
  if (list.some((p) => !Array.isArray(p) || p.length !== 2 || p.some(Array.isArray))) {
    throw new MathShapeError('This needs points with two numbers each.', { hint: FIT });
  }
  const [xs, ys] = mx.transpose(given(list));
  if (new Set(xs.map((x) => simplify(x).key)).size <= n) {
    throw new MathUnsolvedError(`The degree ${n} needs at least ${count(n + 1, 'point')} with different x.`);
  }
  const m = xs.map((x) => Array.from({ length: n + 1 }, (_, k) => (k ? mx.tidy(power(x, num(k))) : ONE)));
  const [square, right, middle] = normal(m, ys);
  const found = weights(right, square)[0];
  const out = add(...found.map((c, k) => (k ? mul(c, power(sym('x'), num(k))) : c)));
  const rest = less(ys, ONE, apply(m, found));
  const total = mx.dot(rest, rest);
  const steps = [
    ['Each point gives a row. The columns stand for 1, x, x^2 and so on.', table(m)],
    ...middle,
    ['Solve this system. These are the numbers in front of 1, x, x^2 and so on.', row(found)],
    ['Write the polynomial.', treeOf(out)],
  ];
  return [out, steps, isZero(total) ? 'It goes through all the points.' : `The squares of the gaps add up to ${say(total)}.`];
}
