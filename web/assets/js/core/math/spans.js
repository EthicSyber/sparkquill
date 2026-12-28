/**
 * Mixing vectors: linear combinations, the weights of a mix, vectors that
 * depend on each other, and how alike two of them are. Mirrors
 * src/sparkquill/mathkit/spans.py. Every function that is exported gives back
 * [value, steps, note].
 */
import { MathLimitError, MathShapeError, MathUnsolvedError } from '../errors.js';
import { simplify } from './algebra.js';
import { MINUS, ZERO, add, div, isZero, letters, mul, neg, num, treeOf } from './expr.js';
import * as mx from './matrix.js';
import { gcdBig } from './rational.js';
import { toText } from './syntax.js';
import { dotTree, lengthOf, lengthTree } from './vectors.js';

const HOW = 'Write the vectors in one more pair of brackets: independent([[1, 2], [3, 4]]).';

export const say = (e) => toText(treeOf(e));
export const row = (v) => ['group', '[', ']', ...v.map(treeOf)];
export const table = (m) => ['group', '[', ']', ...m.map(row)];
export const count = (n, thing) => (n === 1 ? `${n} ${thing}` : `${n} ${thing}s`);

/** Vectors of the same size. */
export function together(vs) {
  if (!Array.isArray(vs) || !vs.length || !vs.every(Array.isArray)) throw new MathShapeError('This needs a list of vectors.', { hint: HOW });
  for (const v of vs) {
    mx.vector(v);
    mx.sameLength(vs[0], v);
  }
  if (Math.max(vs.length, vs[0].length) >= mx.MAX_SIZE) {
    throw new MathLimitError(`There can be at most ${mx.MAX_SIZE - 1} vectors here, with at most ${mx.MAX_SIZE - 1} numbers each.`);
  }
  return vs;
}

export function onlyNumbers(...vs) {
  if (vs.some((v) => v.some((e) => letters(e).length))) throw new MathUnsolvedError('This works only with numbers, not with letters.');
}

/** The vectors side by side, worked down to the reduced form, with the steps. */
export function asColumns(vs, words) {
  const wide = mx.transpose(vs);
  const [done, pivots, after] = mx.rref(wide);
  return [done, pivots, [[words, table(wide)], ...after.map(([s, g]) => [s, table(g)])]];
}

/** The sum of the vectors, each one times its number. */
export function combine(given, list) {
  const [factors, vs] = [mx.vector(given), together(list)];
  if (factors.length !== vs.length) {
    throw new MathShapeError(`Every vector needs one number, and you have ${count(factors.length, 'number')} for ${count(vs.length, 'vector')}.`);
  }
  const parts = vs.map((v, i) => mx.scale(factors[i], [v])[0]);
  const out = mx.transpose(parts).map((column) => mx.tidy(add(...column)));
  const steps = [
    ['Multiply each vector by its number.', ['seq', ...parts.map(row)]],
    ['Add everything that stands at the same place.', row(out)],
  ];
  return [out, steps, ''];
}

/** The numbers that mix the goal from the vectors. */
export function weights(target, list) {
  const [goal, vs] = [mx.vector(target), together(list)];
  mx.sameLength(goal, vs[0]);
  onlyNumbers(goal, ...vs);
  const words = 'Write the vectors as columns, and the goal as the last one. Each row is an equation for the numbers that you look for.';
  const [done, pivots, steps] = asColumns([...vs, goal], words);
  if (pivots.includes(vs.length)) {
    const last = `Row ${pivots.length} says 0 = 1, and that is never true.`;
    return [['word', 'none'], [...steps, [last, null]], "No mix of these vectors gives the goal. It isn't in their span."];
  }
  const out = vs.map((_, k) => (pivots.includes(k) ? done[pivots.indexOf(k)].at(-1) : ZERO));
  const note =
    pivots.length === vs.length
      ? ''
      : "There are endlessly many ways, because the vectors depend on each other. This one leaves out every vector that isn't needed.";
  return [out, [...steps, ['The last column holds the numbers.', row(out)]], note];
}

/** The same relation in the smallest whole numbers, if it has only fractions. The first number that isn't 0 is positive. */
export function whole(v) {
  if (!v.every((e) => e.kind === 'n')) return v;
  const k = v.map((e) => e.args[0].d).reduce((a, b) => (a * b) / gcdBig(a, b), 1n);
  const large = v.map((e) => mul(e, num(k)));
  const common = large.map((e) => e.args[0].n).reduce(gcdBig, 0n);
  const least = large.map((e) => div(e, num(common)));
  return least.find((e) => !isZero(e)).args[0].n < 0n ? least.map(neg) : least;
}

/** Numbers, not all 0, that mix the zero vector: a proof that the vectors depend on each other. */
export function relation(list) {
  const vs = together(list);
  onlyNumbers(...vs);
  const [done, pivots, steps] = asColumns(vs, 'Write the vectors as columns.');
  const free = vs.findIndex((_, k) => !pivots.includes(k));
  if (free < 0) return [['word', 'none'], steps, 'Only zeros mix the zero vector, so the vectors are independent.'];
  const made = vs.map((_, k) => (pivots.includes(k) ? done[pivots.indexOf(k)][free] : ZERO));
  const out = whole(made.map((e, k) => (k === free ? num(1) : mx.tidy(mul(MINUS, e)))));
  const used = made.flatMap((c, k) => (isZero(c) ? [] : [`${say(c)} times vector ${k + 1}`]));
  const words = `Column ${free + 1} has no leading 1. Its numbers say that vector ${free + 1} is ${used.join(' plus ') || 'the zero vector'}.`;
  const more = vs.length - pivots.length;
  const last = ['Bring everything to one side. These numbers mix the zero vector.', row(out)];
  return [out, [...steps, [words, null], last], more === 1 ? '' : `There are ${more} vectors that aren't needed, so there are other relations, too.`];
}

export function independent(list) {
  const vs = together(list);
  onlyNumbers(...vs);
  const [, pivots, steps] = asColumns(vs, 'Write the vectors as columns.');
  const words = `There ${pivots.length === 1 ? 'is' : 'are'} ${count(pivots.length, 'leading 1')} for ${count(vs.length, 'vector')}.`;
  const all = [...steps, [words, null]];
  if (pivots.length === vs.length) return [true, all, 'Each vector brings in something new.'];
  const k = vs.findIndex((_, i) => !pivots.includes(i));
  return [false, all, vs[k].every(isZero) ? `Vector ${k + 1} is the zero vector.` : `Vector ${k + 1} is a mix of the ones before it.`];
}

/** The cosine of the angle between two vectors, in any number of dimensions. */
export function alike(v, w) {
  const [a, b] = [mx.vector(v), mx.vector(w)];
  mx.sameLength(a, b);
  const over = mx.dot(a, b);
  const [p, q] = [lengthOf(a), lengthOf(b)];
  const out = simplify(div(over, mul(p, q)));
  const steps = [
    ['Multiply the parts that belong together, and add.', ['rel', '=', dotTree(a, b), treeOf(over)]],
    ['This is the length of the first one.', ['rel', '=', lengthTree(a), treeOf(p)]],
    ['This is the length of the second one.', ['rel', '=', lengthTree(b), treeOf(q)]],
    ['Divide the dot product by both lengths.', treeOf(out)],
  ];
  return [out, steps, letters(out).length ? '' : '1 means the same direction, 0 means perpendicular, and -1 means the opposite direction.'];
}

export function rank(m) {
  const [, pivots, after] = mx.rref(m);
  if (!pivots.length) return [0n, [], 'Every number in it is 0.'];
  const be = pivots.length === 1 ? 'is' : 'are';
  const last = `${count(pivots.length, 'row')} ${be} left that ${be}n't all zeros.`;
  return [BigInt(pivots.length), [['This is the matrix.', table(m)], ...after.map(([s, g]) => [s, table(g)]), [last, null]], ''];
}
