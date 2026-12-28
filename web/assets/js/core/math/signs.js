/**
 * Numbers with a minus: walks on the number line, pluses and minuses apart,
 * and the sign of a product. Mirrors src/sparkquill/mathkit/signs.py. The
 * functions for the tools take trees, so that a number stays as it was typed,
 * and give back [value, steps, note, table].
 */
import { MathDomainError, MathLimitError, MathSyntaxError } from '../errors.js';
import * as co from './columns.js';
import { is, plus, sameTree } from './data.js';
import * as pt from './parts.js';
import { Q } from './rational.js';

const MAX_TERMS = 24;
const MAX_POWER = 40;
const LIMIT = 10n ** 24n;
const ZERO = new Q(0n);

const say = (v, points) => (points ? co.say(v) : String(v));
const treeOf = (v, points) => (points && co.digitsAfter(v) !== null ? co.treeOf(v) : pt.treeOf(v));
const isLong = (v) => v.abs().n >= LIMIT || v.d >= LIMIT;
const total = (vs) => vs.reduce((a, b) => a.add(b), ZERO);

function checked(v) {
  if (isLong(v)) throw new MathLimitError('These numbers are too long to show every step.');
  return v;
}

/** The number that a tree is, with any minus signs in front. Fractions and mixed numbers count as one number. */
function leaf(t) {
  if (t[0] === 'neg') return leaf(t[1])?.neg() ?? null;
  if (t[0] === 'num') return Q.parse(t[1]);
  const found = pt.read(t);
  return found && new Q(...found);
}

function numberIn(t) {
  const v = leaf(t);
  if (v === null) throw new MathSyntaxError('This needs a number, such as -7, -2.5 or -3/4.');
  return checked(v);
}

/** The numbers of a sum with their signs, and whether each one was a minus in front of a minus. */
function terms(t) {
  const parts = t[0] === 'add' ? t.slice(1) : [t];
  if (parts.some((x) => leaf(x) === null)) throw new MathSyntaxError('This needs numbers with plus and minus between them.', { hint: 'Try -3 + 5 - 8.' });
  if (parts.length > MAX_TERMS) throw new MathLimitError(`This works with up to ${MAX_TERMS} numbers.`);
  return parts.map((x) => [numberIn(x), x[0] === 'neg' && x[1][0] === 'neg']);
}

const signed = (vs, points) => plus(vs.map((v) => (v.sign < 0 ? ['neg', treeOf(v.neg(), points)] : treeOf(v, points))));

/** A sum as a walk on the number line: plus goes to the right, minus to the left. */
export function walk(t) {
  const [[[first], ...more], points] = [terms(t), co.hasPoint(t)];
  let at = first;
  const steps = [[`Start at ${say(at, points)}.`]];
  for (const [v, isDouble] of more) {
    const [size, start] = [say(v.abs(), points), at];
    at = at.add(v);
    let words = isDouble && v.sign > 0 ? `Taking away ${say(v.neg(), points)} is the same as adding ${size}. ` : '';
    words += v.sign
      ? `Go ${size} to the ${v.sign > 0 ? 'right' : 'left'}: from ${say(start, points)} to ${say(at, points)}.`
      : '0 changes nothing, so stay there.';
    if (start.sign * at.sign < 0) words += " That's past zero.";
    else if (v.sign && !at.sign) words += " That's exactly zero.";
    steps.push([words]);
  }
  return [treeOf(at, points), steps];
}

/** A sum with the pluses and the minuses apart. */
export function gather(t) {
  const [all, points] = [terms(t), co.hasPoint(t)];
  const steps = all
    .filter(([v, isDouble]) => isDouble && v.sign > 0)
    .map(([v]) => [`Taking away ${say(v.neg(), points)} is the same as adding ${say(v, points)}.`]);
  const rows = [
    ['plus', all.filter(([v]) => v.sign > 0).map(([v]) => v)],
    ['minus', all.filter(([v]) => v.sign < 0).map(([v]) => v.neg())],
  ];
  for (const [name, vs] of rows) {
    if (vs.length) steps.push([`The numbers with a ${name}:`, is(signed(vs, points), treeOf(total(vs), points))]);
    else steps.push([`There's no number with a ${name}.`]);
  }
  const [more, less] = rows.map(([, vs]) => total(vs));
  const out = more.sub(less);
  if (!out.sign) steps.push(['Both are the same, so nothing is left.']);
  else {
    const [big, small] = out.sign > 0 ? [more, less] : [less, more];
    const [name, result] = out.sign > 0 ? ['plus', 'positive'] : ['minus', 'negative'];
    const line = small.sign ? signed([big, small.neg()], points) : treeOf(big, points);
    steps.push([`There's more ${name}, so the result is ${result}. Take the smaller amount from the larger one.`, is(line, treeOf(big.sub(small), points))]);
  }
  return [treeOf(out, points), steps];
}

/** How many minus signs a product has, the product without them, and its value then. Null if there's something else in it. */
function bare(t) {
  const v = leaf(t);
  if (v !== null) {
    let [inside, minus] = [t, 0];
    while (inside[0] === 'neg') [inside, minus] = [inside[1], minus + 1];
    return [minus, inside, v.abs()];
  }
  if (t[0] === 'neg') {
    const found = bare(t[1]);
    return found && [found[0] + 1, ...found.slice(1)];
  }
  if (t[0] === 'pow') {
    const [base, times] = [bare(t[1]), leaf(t[2])];
    if (!base || times === null || !times.isInt || times.n < 0n || times.n > BigInt(MAX_POWER) || (!times.sign && !base[2].sign)) return null;
    return [base[0] * Number(times.n), ['pow', base[1], t[2]], checked(base[2].pow(times.n))];
  }
  if (t[0] !== 'mul' && t[0] !== 'div') return null;
  const found = t.slice(1).map(bare);
  if (found.includes(null)) return null;
  let out = found[0][2];
  for (const [, , w] of found.slice(1)) {
    if (t[0] === 'div' && !w.sign) throw new MathDomainError("You can't divide by zero.");
    out = checked(t[0] === 'mul' ? out.mul(w) : out.div(w));
  }
  return [found.reduce((a, [m]) => a + m, 0), [t[0], ...found.map(([, x]) => x)], out];
}

/** The sign of a product, a quotient or a power, by counting the minus signs. */
export function signs(t) {
  const [found, points] = [bare(t), co.hasPoint(t)];
  if (!found) throw new MathSyntaxError('This needs numbers with times and divided by between them.', { hint: 'Try (-2)*3*(-4) or (-2)^5.' });
  const [minus, plain, size] = found;
  if (!size.sign) return [treeOf(size, points), [['One of the numbers is 0, so the result is 0, with or without a minus.']]];
  const isOdd = minus % 2 === 1;
  let words = `There are ${minus} minus signs. That's an even number: they cancel in pairs, so the result is positive.`;
  if (!minus) words = "There's no minus sign, so the result is positive.";
  else if (minus === 1) words = "There's one minus sign, so the result is negative.";
  else if (isOdd) words = `There are ${minus} minus signs. That's an odd number: one is left over, so the result is negative.`;
  const steps = [[words]];
  let bottom = t;
  while (bottom[0] === 'neg') bottom = bottom[1];
  if (bottom[0] === 'pow' && leaf(bottom[2]).n > 1n && bare(bottom[1])[0]) {
    steps.unshift([`The minus is in the brackets, so it counts ${leaf(bottom[2])} times.`]);
  }
  if (!sameTree(plain, treeOf(size, points)) || !minus) steps.push(['Calculate without the signs.', is(plain, treeOf(size, points))]);
  const out = isOdd ? size.neg() : size;
  if (isOdd) steps.push([`Put the minus back: ${say(out, points)}.`]);
  return [treeOf(out, points), steps];
}

/** The number on the other side of zero, just as far away. */
export function opposite(t) {
  const [v, points] = [numberIn(t), co.hasPoint(t)];
  if (!v.sign) return [treeOf(v, points), [['0 is its own opposite.']]];
  const size = say(v.abs(), points);
  const [here, there] = v.sign < 0 ? ['left', 'right'] : ['right', 'left'];
  return [treeOf(v.neg(), points), [[`${say(v, points)} is ${size} to the ${here} of 0. Its opposite is ${size} to the ${there}.`]]];
}

/** How far two numbers are apart on the number line. */
export function howFar(s, t) {
  const points = co.hasPoint(s) || co.hasPoint(t);
  const [a, b] = [numberIn(s), numberIn(t)].sort((x, y) => x.cmp(y));
  const out = b.sub(a);
  const value = treeOf(out, points);
  if (!out.sign) return [value, [["It's the same number, so the distance is 0."]]];
  if (!a.sign || !b.sign) return [value, [[`One of them is 0, so it's how far the other one is from 0: ${say(out, points)}.`]]];
  if (a.sign < 0 && b.sign > 0) {
    const [one, left, two] = [say(a, points), say(a.neg(), points), say(b, points)];
    const words = `${one} is ${left} to the left of 0, and ${two} is ${two} to the right. 0 is in between, so add the two ways.`;
    return [value, [[words, is(signed([a.neg(), b], points), value)]]];
  }
  const [near, far] = a.sign < 0 ? [b.neg(), a.neg()] : [a, b];
  const words = `Both are on the same side of 0, ${say(far, points)} and ${say(near, points)} away. So take the shorter way from the longer one.`;
  return [value, [[words, is(signed([far, near.neg()], points), value)]]];
}

/** What to say about a single calculation in which a minus matters, such as 3 - 8 or -3*4. Null about any other one. */
export function oneStep(t) {
  if (t[0] === 'add') {
    const vs = t.slice(1).map(leaf);
    if (vs.length !== 2 || vs.includes(null) || vs.some((v) => !v.isInt || isLong(v))) return null;
    const isDouble = t[2][0] === 'neg' && t[2][1][0] === 'neg';
    return vs[0].sign < 0 || total(vs).sign < 0 || isDouble ? walk(t)[1] : null;
  }
  if (t[0] === 'neg' && t[1][0] === 'neg' && t[1][1][0] === 'num') {
    const n = t[1][1][1];
    return [[`A minus in front of a number gives its opposite, and the opposite of -${n} is ${n}.`]];
  }
  const bottom = t[0] === 'neg' ? t[1] : t;
  if (!['mul', 'div', 'pow'].includes(bottom[0]) || bottom.length !== 3) return null;
  const [one, two] = bottom.slice(1).map(leaf);
  if (!one?.isInt || !two?.isInt) return null;
  if (bottom[0] === 'pow' && (t[0] === 'neg' || bottom[1][0] !== 'neg')) return null;
  let found;
  try {
    found = bare(t);
  } catch (err) {
    if (err instanceof MathLimitError || err instanceof MathDomainError) return null;
    throw err;
  }
  return found?.[0] && found[2].isInt ? signs(t)[1] : null;
}
