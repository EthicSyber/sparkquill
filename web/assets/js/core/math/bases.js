/**
 * Spaces and bases: what a matrix loses and what it reaches, and the same
 * vector or machine in other directions. Mirrors
 * src/sparkquill/mathkit/bases.py. Every function that is exported gives back
 * [value, steps, note].
 */
import { MathDomainError, MathShapeError, MathUnsolvedError } from '../errors.js';
import { simplify } from './algebra.js';
import { add, isZero, mul, num, power, sym, treeOf } from './expr.js';
import * as mx from './matrix.js';
import { asColumns, count, onlyNumbers, rank, table, together, weights } from './spans.js';

/** The reduced form, the places of the leading ones, and the steps with the matrix as the first one. */
function down(m) {
  const [done, pivots, after] = mx.rref(m);
  return [done, pivots, [['This is the matrix.', table(m)], ...after.map(([s, g]) => [s, table(g)])]];
}

/** `column 2` or `columns 1, 2 and 4`. */
function listed(places, thing) {
  const names = places.map((k) => String(k + 1));
  return names.length === 1 ? `${thing} ${names[0]}` : `${thing}s ${names.slice(0, -1).join(', ')} and ${names.at(-1)}`;
}

/** The places that aren't in the list. */
const missing = (n, places) => Array.from({ length: n }, (_, k) => k).filter((k) => !places.includes(k));

/** Vectors that span everything that the matrix sends to zero. */
export function lost(m) {
  const found = mx.nullspace(mx.check(m));
  const [, pivots, steps] = down(m);
  if (!found.length) {
    return [found, [...steps, ['Every column has a leading 1, so no letter is free.', null]], 'Only the zero vector is sent to zero.'];
  }
  const free = missing(m[0].length, pivots);
  const words = `There's no leading 1 in ${listed(free, 'column')}, so ${free.length === 1 ? 'its letter is' : 'their letters are'} free.`;
  const last = 'Set one free letter to 1 and the others to 0, and read off the rest. Do this for each free letter.';
  return [found, [...steps, [words, null], [last, table(found)]], ''];
}

/** How many directions the matrix loses. */
export function nullity(m) {
  const [r, steps] = rank(mx.check(m));
  const n = BigInt(m[0].length);
  const [all, used, left] = [n, r, n - r].map((v) => ['num', String(v)]);
  return [n - r, [...steps, ['Take the rank away from the number of columns.', ['rel', '=', ['add', all, ['neg', used]], left]]], ''];
}

/** The columns that are needed for everything that can come out. */
export function columns(m) {
  const [, pivots, steps] = down(mx.check(m));
  if (!pivots.length) return [[], steps, 'Only the zero vector can come out.'];
  const out = pivots.map((k) => mx.transpose(m)[k]);
  return [out, [...steps, [`The leading ones are in ${listed(pivots, 'column')}. Take these from the matrix at the start.`, table(out)]], ''];
}

/** Rows that span the same as all the rows. */
export function rows(m) {
  const [done, pivots, steps] = down(mx.check(m));
  if (!pivots.length) return [[], steps, 'All rows are zero.'];
  const out = done.slice(0, pivots.length);
  return [out, [...steps, ["Row moves don't change what the rows can reach. So take the rows that aren't all zeros.", table(out)]], ''];
}

/** The vectors of a list that aren't a mix of the ones before them. */
export function basis(list) {
  const vs = together(list);
  onlyNumbers(...vs);
  const [, pivots, steps] = asColumns(vs, 'Write the vectors as columns.');
  if (!pivots.length) return [[], steps, "They're all zero, so their span is only the zero vector."];
  const out = pivots.map((k) => vs[k]);
  const gone = missing(vs.length, pivots);
  const last = `The leading ones are in ${listed(pivots, 'column')}, so keep ${listed(pivots, 'vector')}.`;
  return [out, [...steps, [last, table(out)]], gone.length ? `You can leave out ${listed(gone, 'vector')}.` : 'All of them are needed.'];
}

function independentOnes(list) {
  const vs = together(list);
  onlyNumbers(...vs);
  if (mx.rref(vs)[1].length < vs.length) throw new MathDomainError("These vectors depend on each other, so they aren't a basis.");
  return vs;
}

/** How much of each basis vector is in a vector. */
export function coords(v, list) {
  const [out, steps, note] = weights(v, independentOnes(list));
  return [out, steps, note || 'These numbers belong to the basis vectors, in the same order.'];
}

/** The matrix of the same machine for somebody who measures with other directions. */
export function inBasis(given, list) {
  const [m, vs] = [mx.check(given, true), independentOnes(list)];
  const n = m.length;
  if (vs.length !== n || vs[0].length !== n) {
    throw new MathShapeError(`The matrix has ${count(n, 'column')}, so the basis needs ${count(n, 'vector')} with ${count(n, 'number')} each.`);
  }
  const p = mx.transpose(vs);
  const [back, there] = [mx.inverse(p), mx.matMul(m, p)];
  const out = mx.matMul(back, there);
  const steps = [
    ['Write the basis vectors as the columns of P. It translates from the new numbers to the usual ones.', ['rel', '=', ['sym', 'P'], table(p)]],
    ['Then let the matrix work.', table(there)],
    ['This is the inverse of P. It translates back.', table(back)],
    ['Multiply it from the left.', table(out)],
  ];
  return [out, steps, ''];
}

/** A matrix as the columns that it needs, times how to mix them. */
export function needed(given) {
  const m = mx.check(given);
  const [done, pivots, steps] = down(m);
  if (!pivots.length) throw new MathDomainError("Every number in it is 0, so there's nothing to take apart.");
  const [c, r] = [mx.transpose(pivots.map((k) => mx.transpose(m)[k])), done.slice(0, pivots.length)];
  const [a, b] = [m.length * m[0].length, pivots.length * (m.length + m[0].length)];
  const all = [
    ...steps,
    [`The leading ones are in ${listed(pivots, 'column')}. Take these from the matrix at the start.`, table(c)],
    ["The rows that aren't all zeros say how each column is mixed from them.", table(r)],
  ];
  return [[c, r], all, b < a ? `That's ${b} numbers instead of ${a}.` : ''];
}

function pair(p) {
  if (!Array.isArray(p) || p.length !== 2 || p.some(Array.isArray)) {
    throw new MathShapeError('This needs points with two numbers each.', { hint: 'Write interpolate([1, 2], [2, 5], [3, 10]).' });
  }
  return mx.vector(p);
}

/** The polynomial of the lowest degree through all the points. */
export function through(list) {
  const points = together(list.map(pair));
  onlyNumbers(...points);
  const n = points.length;
  if (new Set(points.map(([x]) => simplify(x).key)).size < n) {
    throw new MathUnsolvedError('Two points have the same x, so no function goes through all of them.');
  }
  const wide = points.map(([x, y]) => [...points.map((_, k) => (k ? mx.tidy(power(x, num(k))) : num(1))), y]);
  const [done, , after] = mx.rref(wide);
  const found = done.map((r) => r.at(-1));
  const out = add(...found.map((c, k) => (k ? mul(c, power(sym('x'), num(k))) : c)));
  const steps = [
    ['Each point gives one equation. The columns stand for 1, x, x^2 and so on, and the last one is y.', table(wide)],
    ...after.map(([s, g]) => [s, table(g)]),
    ['The last column holds the numbers in front of 1, x, x^2 and so on.', treeOf(out)],
  ];
  const isLower = n > 1 && isZero(found.at(-1));
  return [out, steps, isLower ? `${count(n, 'point')} would allow the degree ${n - 1}, but a lower one is enough here.` : ''];
}
