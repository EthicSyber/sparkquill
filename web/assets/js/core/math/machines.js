/**
 * Matrices as machines: what one does to a vector, how to build one, and how to
 * take one apart. Mirrors src/sparkquill/mathkit/machines.py. Every function
 * that is exported gives back [value, steps, note].
 */
import { MathDomainError, MathShapeError, MathSyntaxError, MathUnsolvedError } from '../errors.js';
import { simplify } from './algebra.js';
import { ONE, ZERO, add, div, fn, isZero, letters, mul, neg, num, sub, treeOf } from './expr.js';
import * as mx from './matrix.js';
import { toText } from './syntax.js';

const AXES = ['x', 'y', 'z'];

const say = (e) => toText(treeOf(e));
const row = (v) => ['group', '[', ']', ...v.map(treeOf)];
const table = (m) => ['group', '[', ']', ...m.map(row)];
const is = (name, m) => ['rel', '=', ['sym', name], table(m)];
const drawn = (steps) => steps.map(([s, g]) => [s, table(g)]);

/** A vector that has a direction. */
function arrow(given) {
  const v = mx.vector(given);
  if (v.every(isZero)) throw new MathDomainError('The zero vector has no direction.');
  return v;
}

/** What the matrix makes of a vector, as a mix of its columns. */
export function use(given, list) {
  const [m, v] = [mx.check(given), mx.vector(list)];
  if (v.length !== m[0].length) {
    throw new MathShapeError(`The matrix has ${m[0].length} columns, so the vector needs ${m[0].length} numbers and not ${v.length}.`);
  }
  const parts = mx.transpose(m).map((column, i) => mx.scale(v[i], [column])[0]);
  const out = mx.transpose(parts).map((place) => mx.tidy(add(...place)));
  const steps = [
    ['Multiply each column by the number that belongs to it.', ['seq', ...parts.map(row)]],
    ['Add everything that stands at the same place.', row(out)],
  ];
  return [out, steps, ''];
}

/** The one matrix that takes each start to its goal. */
export function sends(from, to) {
  const [starts, goals] = [mx.check(from), mx.check(to)];
  if (starts.length !== goals.length) {
    throw new MathShapeError('Every start needs one goal.', { hint: 'Write both as lists: sends([[1, 1], [1, 2]], [[3, 0], [4, 1]]).' });
  }
  const n = starts[0].length;
  if (starts.some((r) => r.some((e) => letters(e).length))) throw new MathUnsolvedError('The starts can have only numbers in them, and no letters.');
  if (starts.length < n) {
    throw new MathUnsolvedError(`${starts.length} of ${n} starts are there. Many matrices fit, because nothing says where the other directions go.`);
  }
  if (starts.length > n || mx.rref(starts)[1].length < n) {
    throw new MathUnsolvedError("The starts depend on each other, so they can't be chosen freely.", { hint: `Take ${n} independent vectors as starts.` });
  }
  const [a, b] = [mx.transpose(starts), mx.transpose(goals)];
  const back = mx.inverse(a);
  const out = mx.matMul(b, back);
  const steps = [
    ['Write the starts as the columns of S, and the goals as the columns of G. Then M*S = G.', ['seq', is('S', a), is('G', b)]],
    ['Undo S. This is its inverse.', table(back)],
    ['Multiply from the right: M is G times the inverse of S.', table(out)],
  ];
  return [out, steps, ''];
}

/** A turn to the left, in the plane or around one of the axes in space. */
export function turn(angle, axis = null) {
  if (Array.isArray(angle)) {
    throw new MathSyntaxError('A turn needs an angle.', { hint: 'Write turn(90°), or turn(90°, z) to turn around the z-axis.' });
  }
  const [c, s] = ['cos', 'sin'].map((name) => simplify(fn(name, angle)));
  const flat = [
    [c, neg(s)],
    [s, c],
  ];
  if (axis === null) {
    const words = 'The first column is where (1, 0) goes, and the second one where (0, 1) goes.';
    return [flat, [[words, ['seq', row([c, s]), row([neg(s), c])]]], ''];
  }
  const k = AXES.indexOf(axis.key);
  if (k < 0) throw new MathSyntaxError('The axis is x, y or z.', { hint: 'Write turn(90°, z).' });
  const [i, j] = [(k + 1) % 3, (k + 2) % 3];
  const out = mx.identity(3);
  [out[i][i], out[i][j], out[j][i], out[j][j]] = [c, neg(s), s, c];
  return [out, [[`The ${AXES[k]}-axis stays where it is, and the plane of the other two axes turns.`, table(flat)]], ''];
}

/** The matrix that drops every vector straight onto the line along v. */
export function shadow(given) {
  const v = arrow(given);
  const each = v.map((a) => v.map((b) => mul(a, b)));
  const size = simplify(mx.dot(v, v));
  const out = each.map((r) => r.map((e) => mx.tidy(div(e, size))));
  const steps = [
    ['Multiply each number of the vector by each one.', table(each.map((r) => r.map(mx.tidy)))],
    [`Divide by the square of its length, ${say(size)}.`, table(out)],
  ];
  return [out, steps, ''];
}

/** The matrix that mirrors in the line along v. */
export function mirror(given) {
  const [onto] = shadow(given);
  const out = onto.map((r, i) => r.map((e, j) => mx.tidy(sub(mul(num(2), e), i === j ? ONE : ZERO))));
  const steps = [
    ['This matrix drops everything onto the line.', table(onto)],
    ['The mirror goes twice as far: 2 times this matrix, less the identity.', table(out)],
  ];
  return [out, steps, ''];
}

/** Sliding as a matrix, with one more row and column. */
export function shift(given) {
  const v = mx.vector(given);
  const out = mx.identity(v.length + 1);
  v.forEach((e, i) => {
    out[i][v.length] = e;
  });
  const words = 'Take the identity with one more row and column, and write the vector into the last column.';
  return [out, [[words, table(out)]], 'Every point gets a 1 as its last number.'];
}

const times = (c) => (c.key === '1' ? '' : `${say(c)} times `);

/** Zeros below the diagonal: the triangle, the factors, the order of the rows, and the steps. */
function down(given) {
  const m = given.map((r) => [...r]);
  const n = m.length;
  const [low, order, steps] = [mx.identity(n), m.map((_, k) => k), []];
  for (let k = 0; k < n; k++) {
    const at = m.findIndex((r, i) => i >= k && !isZero(r[k]));
    if (at < 0) continue;
    if (at !== k) {
      [m[k], m[at]] = [m[at], m[k]];
      [order[k], order[at]] = [order[at], order[k]];
      for (let c = 0; c < k; c++) [low[k][c], low[at][c]] = [low[at][c], low[k][c]];
      steps.push([`Swap row ${k + 1} and row ${at + 1}.`, m.map((r) => [...r])]);
    }
    for (let r = k + 1; r < n; r++) {
      if (isZero(m[r][k])) continue;
      const c = mx.tidy(div(m[r][k], m[k][k]));
      m[r] = m[r].map((a, i) => mx.tidy(sub(a, mul(c, m[k][i]))));
      low[r][k] = c;
      const minus = c.kind !== 'n' || c.args[0].n > 0n;
      const words = `${minus ? 'Subtract' : 'Add'} ${times(minus ? c : neg(c))}row ${k + 1} ${minus ? 'from' : 'to'} row ${r + 1}.`;
      steps.push([words, m.map((q) => [...q])]);
    }
  }
  return [m, low, order, steps];
}

/** A matrix as a lower triangle times an upper one. */
export function split(given) {
  const [up, low, order, after] = down(mx.check(given, true));
  const straight = order.every((k, i) => k === i);
  const rows = order.map((k) => k + 1).join(', ');
  const steps = drawn(after);
  if (!straight) steps.push([`The order of the rows is now ${rows}.`, null]);
  const words = 'What is left is U. The numbers that you multiplied the rows by go into L, each one where it made its zero.';
  steps.push([words, ['seq', is('L', low), is('U', up)]]);
  return [[low, up], steps, straight ? 'L times U is the matrix.' : `L times U is the matrix with its rows in the order ${rows}.`];
}

/** The determinant of a larger matrix, by way of a triangle. */
export function determinant(m) {
  const out = mx.det(m);
  if (m.some((r) => r.some((e) => letters(e).length))) return [out, [], ''];
  const [up, , , after] = down(m);
  const swaps = after.filter(([s]) => s.startsWith('Swap')).length;
  const steps = drawn(after);
  if (swaps) steps.push([`Each swap changes the sign, and there ${swaps === 1 ? 'was 1 swap' : `were ${swaps} swaps`}.`, null]);
  const product = ['mul', ...up.map((r, k) => treeOf(r[k]))];
  steps.push(['Multiply the numbers on the diagonal.', ['rel', '=', swaps % 2 ? ['neg', product] : product, treeOf(out)]]);
  return [out, steps, ''];
}
