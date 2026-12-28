/**
 * Decimals by hand: what the digits after the point are worth, the columns,
 * long division that goes on, and the way to a fraction and back. Mirrors
 * src/sparkquill/mathkit/tenths.py. The functions for the tools give back
 * [value, steps, note, table].
 */
import { MathDomainError, MathLimitError, MathSyntaxError } from '../errors.js';
import * as co from './columns.js';
import { LOW, MAX_DIGITS, SMALL, digitsAfter, hasPoint, named, numberIn, placeName, point, said, say, ten, treeOf } from './columns.js';
import { is, plus } from './data.js';
import * as pt from './parts.js';
import { Q } from './rational.js';

const MAX_AFTER = LOW.length; // so many digits after the point in the columns
const MAX_REPEAT = 60; // so many digits that repeat
const MAX_GOES = 24; // so many digits of an answer that doesn't end
const ONE = new Q(1n);

const many = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
const isWhole = (...vs) => vs.every((v) => v.d === 1n);
const isBelow = (a, b) => a.cmp(b) < 0;
const sameAs = (a, b) => a.cmp(b) === 0;

/** Whether the digits after the point end: then only 2s and 5s are in the denominator. */
function ends(v) {
  let left = v.d;
  for (const p of [2n, 5n]) while (left % p === 0n) left /= p;
  return left === 1n;
}

/** Some numbers without their points, all with the same number of digits after it, and that number. */
function cut(...vs) {
  const all = vs.map(digitsAfter);
  if (all.includes(null) && vs.every(ends)) throw new MathLimitError(`This works with up to ${MAX_AFTER} digits after the point.`);
  if (all.includes(null)) throw new MathDomainError('This needs a decimal that ends.', { hint: "todecimal(1/3) shows one that doesn't." });
  if (vs.some((v) => v.n < 0n)) throw new MathDomainError('This works with numbers from 0 up.');
  const after = Math.max(...all);
  if (after > MAX_AFTER) throw new MathLimitError(`This works with up to ${MAX_AFTER} digits after the point.`);
  const ns = vs.map((v) => (v.n * ten(after)) / v.d);
  if (ns.some((n) => n >= co.LIMIT)) throw new MathLimitError(`This works for numbers with up to ${MAX_DIGITS} digits.`);
  return [ns, after];
}

// --- what the digits are worth ----------------------------------------------

/** What each digit of a number is worth. */
export function places(v) {
  if (isWhole(v)) return co.places(v.n);
  const [[n], after] = cut(v);
  const digits = [...point(n, after).replace('.', '')];
  const worth = digits.map((d, k) => {
    const i = digits.length - 1 - k - after;
    return [d, i, i < 0 ? new Q(BigInt(d), ten(-i)) : new Q(BigInt(d) * ten(i))];
  });
  const steps = worth.map(([d, i, x]) => [
    d === '0' ? `${named(i)}: the 0 is worth nothing, but it holds the place.` : `${named(i)}: the ${d} is worth ${say(x)}.`,
  ]);
  const table = { head: ['Digit', 'Place', 'Worth'], rows: worth.map(([d, i, x]) => [d, placeName(i), say(x)]) };
  return [plus(worth.filter(([d]) => d !== '0').map(([, , x]) => treeOf(x))), steps, `In words: ${words(v)[0][1]}.`, table];
}

/** A number in words. */
export function words(v) {
  if (v.n < 0n) {
    const [said, steps, ...more] = words(v.neg());
    return [['word', `minus ${said[1]}`], [['The number is below zero, so it starts with minus.'], ...steps], ...more];
  }
  if (isWhole(v)) return co.words(v.n);
  const [[n], after] = cut(v);
  const [whole, rest] = [n / ten(after), n % ten(after)];
  const spoken = [...String(rest).padStart(after, '0')].map((d) => SMALL[d]).join(' ');
  const last = rest === 1n ? placeName(-after).replace(/s$/, '') : placeName(-after);
  const steps = [[`Before the point: ${said(whole)}.`], [`After the point, say one digit after the other: ${spoken}.`]];
  return [['word', `${said(whole)} point ${spoken}`], steps, `The digits after the point are ${said(rest)} ${last}.`];
}

/** Which of two numbers is larger. Numbers with a point are compared digit by digit, and fractions with equal pieces. */
export function compare([s, a], [t, b]) {
  const [i, j] = [digitsAfter(a), digitsAfter(b)];
  if (!(hasPoint(s) || hasPoint(t)) || i === null || j === null) return pt.compare(a, b);
  const gap = a.cmp(b);
  const value = ['rel', ['<', '=', '>'][gap + 1], treeOf(a), treeOf(b)];
  if (!gap) return [value, [['They are the same. Zeros at the end, after the point, change nothing.']]];
  if (a.n < 0n || b.n < 0n) return [value, [[`${say(gap < 0 ? a : b)} is further to the left on the number line.`]]];
  const word = gap < 0 ? 'less' : 'more';
  const [[x, y], after] = cut(a, b);
  const [p, q] = [x / ten(after), y / ten(after)];
  if (p !== q) return [value, [[`The whole numbers decide: ${p} is ${word} than ${q}.`]]];
  const steps = i === j ? [] : [[`Write both with ${many(after, 'digit')} after the point: ${point(x, after)} and ${point(y, after)}.`]];
  const [one, two] = [x, y].map((n) => String(n % ten(after)).padStart(after, '0'));
  const k = [...one].findIndex((d, at) => d !== two[at]);
  const before = k ? 'The digits before them are the same.' : 'The whole numbers are the same.';
  steps.push([`${named(-k - 1)}: ${one[k]} is ${word} than ${two[k]}, and that decides it. ${before}`]);
  return [value, steps];
}

/** A number rounded to a multiple of 0.1, 10 or any other unit. A number in the middle goes up. */
export function nearest(v, unit) {
  if (isWhole(v, unit)) return co.nearest(v.n, unit.n);
  if (unit.n <= 0n) throw new MathDomainError('Round to 0.1, 10 or another number above 0.');
  if (v.n < 0n) throw new MathDomainError('This works with numbers from 0 up.');
  const most = new Q(co.LIMIT);
  if ([v, unit, ONE.div(unit)].some((x) => !isBelow(x, most))) throw new MathLimitError(`This works for numbers with up to ${MAX_DIGITS} digits.`);
  const low = v.sub(v.mod(unit));
  const high = low.add(unit);
  const after = digitsAfter(unit) ?? 0;
  /** With as many digits after the point as the unit has, so 3.50 keeps its zero. */
  const show = (x) => ((x.n * ten(after)) % x.d ? say(x) : point((x.n * ten(after)) / x.d, after));
  const asValue = (x) => (digitsAfter(x) === null ? pt.treeOf(x) : ['num', show(x)]);
  if (sameAs(low, v)) return [asValue(v), [[`${say(v)} is a multiple of ${say(unit)} already.`]]];
  const middle = low.add(unit.div(new Q(2n)));
  const best = isBelow(v, middle) ? low : high;
  const where = sameAs(v, middle) ? 'exactly in the middle, and that goes up' : `${best === high ? 'above' : 'below'} the middle, so ${show(best)} is closer`;
  return [asValue(best), [[`${say(v)} is between ${show(low)} and ${show(high)}.`], [`The middle is ${say(middle)}. ${say(v)} is ${where}.`]]];
}

// --- in columns -------------------------------------------------------------

/** A sum, a difference, a product or a division as it's written by hand. Points stand under points. */
export function column(t) {
  if (!hasPoint(t)) return co.column(t);
  const [kind, ...parts] = t;
  const minus = parts.map((x) => x[0] === 'neg');
  const vs = ['add', 'mul', 'div'].includes(kind) ? parts.map((x) => numberIn(x[0] === 'neg' ? x[1] : x)) : [];
  if (!vs.length || vs.some((v) => v === null || v.n < 0n)) {
    throw new MathSyntaxError('This needs numbers with one sign between them.', { hint: 'Try 3.75 + 12.4, 10 - 2.35, 2.5 * 1.36 or 7.5/4.' });
  }
  if (kind === 'div') return divide(...vs);
  const isSum = !minus.includes(true);
  if (kind === 'add' && (isSum || (vs.length === 2 && !minus[0]))) {
    const [ns, after] = cut(...vs);
    const filled = new Set(vs.map(digitsAfter)).size === 1 ? '' : ' Fill up with zeros.';
    const [out, steps, ...more] = isSum ? co.addUp(ns, after) : co.takeAway(...ns, after);
    return [treeOf(new Q(out, ten(after))), [[`Write the points below each other.${filled}`], ...steps], ...more];
  }
  if (kind === 'mul' && vs.length === 2 && isSum) return multiply(...vs);
  throw new MathSyntaxError('Only a sum can have more than two numbers here.', { hint: 'Do one step after the other.' });
}

function multiply(a, b) {
  const [[p], i] = cut(a);
  const [[q], j] = cut(b);
  const [n, steps, , table] = co.column(['mul', ['num', String(p)], ['num', String(q)]]);
  const counted = point(n, i + j);
  const right = say(a.mul(b));
  const ends = counted === right ? '' : ` The zeros at the end can go: ${right}.`;
  const first = [`Leave out the points and multiply ${p} by ${q}.`];
  const last = [`Count the digits after the points: ${i} and ${j}, so ${i + j} in the answer: ${counted}.${ends}`];
  return [treeOf(a.mul(b)), [first, ...steps, last], '', table];
}

function goes(b, now) {
  const [q, rest] = [now / b, now % b];
  if (!q) return `${b} doesn't fit into ${now}, so write 0.`;
  return `${b} goes into ${now} ${q === 1n ? 'once' : `${q} times`}, and ${rest} ${rest > 1n ? 'are' : 'is'} left.`;
}

/** Long division that goes on after the point, until nothing is left or the digits repeat. */
function divide(a, b) {
  if (!b.n) throw new MathDomainError("You can't divide by 0.");
  cut(a, b);
  const move = digitsAfter(b);
  const shift = new Q(ten(move));
  const d = b.mul(shift).n;
  const top = say(a.mul(shift));
  const [steps, rows, seen] = [[], [], new Map()];
  if (move) steps.push([`Move both points ${many(move, 'place')} to the right, so that you divide by a whole number: ${top} ÷ ${d}.`]);
  const [whole, later = ''] = top.split('.');
  let at = 1;
  while (at < whole.length && BigInt(whole.slice(0, at)) < d) at += 1;
  const coming = [['first', whole.slice(0, at)], ...[...whole.slice(at)].map((c) => ['whole', c]), ...[...later].map((c) => ['after', c])];
  let [out, tail, block, now] = ['', '', '', 0n];
  for (let k = 0; k < coming.length || (now && tail.length < MAX_GOES); k += 1) {
    const isNew = k >= coming.length;
    const [where, digit] = isNew ? ['after', '0'] : coming[k];
    if (isNew) {
      if (seen.has(now)) {
        block = tail.slice(seen.get(now));
        break;
      }
      seen.set(now, tail.length);
    }
    now = now * ten(digit.length) + BigInt(digit);
    const bring = where === 'first' ? '' : `Bring down ${isNew ? 'a 0' : `the ${digit}`}: ${now}. `;
    const begin = where === 'after' && !tail ? 'The whole number is done, so write a point in the answer. ' : '';
    steps.push([`${begin}${bring}${goes(d, now)}`]);
    const q = now / d;
    rows.push([now, q, q * d, now % d].map(String));
    if (where === 'after') tail += q;
    else out += q;
    now %= d;
  }
  const table = { head: ['You have', `${d} goes in`, 'Take away', 'Left'], rows };
  if (!now) return [treeOf(a.div(b)), steps, `Check: ${say(a.div(b))} * ${say(b)} = ${say(a)}.`, table];
  if (block) {
    steps.push([`${now} was left before, so from here on, everything repeats.`]);
    const isOne = block.length === 1;
    const note = `The ${isOne ? 'digit' : 'digits'} ${block} ${isOne ? 'repeats' : 'repeat'} without end.`;
    return [['word', `${out}.${tail}${block.repeat(isOne ? 2 : 1)}…`], steps, note, table];
  }
  const note = `It goes on. At some point the digits repeat, because there are only ${d - 1n} different numbers that can be left.`;
  return [['word', `${out}.${tail}…`], steps, note, table];
}

// --- to a fraction and back -------------------------------------------------

/** A fraction as a decimal: with the bottom 10, 100 or 1000 if that works, and by dividing if it doesn't. */
export function toDecimal(v) {
  if (v.n < 0n) throw new MathDomainError('This works with numbers from 0 up.');
  const [a, b, after] = [v.n, v.d, digitsAfter(v)];
  if (a >= ten(MAX_AFTER) || b >= ten(MAX_AFTER)) throw new MathLimitError(`This works for numbers with up to ${MAX_AFTER} digits.`);
  if (b === 1n) return [treeOf(v), [["It's a whole number already."]]];
  if (after === null || after > 3) {
    const [value, steps, ...more] = divide(new Q(a), new Q(b));
    return [value, [[`The bar means divided by, so divide ${a} by ${b}.`], ...steps], ...more];
  }
  const k = ten(after) / b;
  const longer = pt.over(a * k, ten(after));
  const steps = [[`${a * k} ${placeName(-after)}: that's ${many(after, 'digit')} after the point.`, is(longer, treeOf(v))]];
  if (k > 1n) steps.unshift([`Make the bottom ${ten(after)}: multiply the top and the bottom by ${k}.`, is(pt.treeOf(v), longer)]);
  return [treeOf(v), steps];
}

/** A decimal as a fraction. The second value holds the digits that repeat after it. */
export function toFraction(t, block = null) {
  const v = numberIn(t);
  if (v === null || v.n < 0n) {
    throw new MathSyntaxError('This needs a decimal from 0 up, such as 0.375.', { hint: 'For 0.1666…, write tofraction(0.1, 6).' });
  }
  const after = (t[1].split('.')[1] ?? '').length;
  if (after > MAX_AFTER || !isBelow(v, new Q(ten(MAX_AFTER)))) throw new MathLimitError(`This works with up to ${MAX_AFTER} digits after the point.`);
  const n = (v.n * ten(after)) / v.d;
  if (block === null) {
    if (!after) return [treeOf(v), [["It's a whole number already."]]];
    const first = [`${many(after, 'digit')} after the point, so these are ${placeName(-after)}.`, is(t, pt.over(n, ten(after)))];
    const note = isBelow(v, ONE) || isWhole(v) ? '' : `As a mixed number, that's ${pt.sayMixed(v)}.`;
    return [pt.treeOf(v), [first, ...pt.shorter(n, ten(after))], note];
  }
  const digits = block[0] === 'num' ? block[1] : '';
  if (!/^\d+$/.test(digits)) {
    throw new MathSyntaxError('The second value has to be the digits that repeat.', { hint: 'For 0.1666…, write tofraction(0.1, 6).' });
  }
  if (digits.length > MAX_REPEAT) throw new MathLimitError(`This works with up to ${MAX_REPEAT} digits that repeat.`);
  const long = digits.length;
  const all = BigInt(`${n}${digits}`) - n;
  const low = ten(after) * (ten(long) - 1n);
  const [whole, tail = ''] = t[1].split('.');
  /** The number with its point moved, and a few of the digits that repeat. */
  const moved = (k) => {
    let line = whole + tail + digits.repeat(long === 1 ? 3 : 2);
    while (line.length < whole.length + k + long) line += digits;
    const end = whole.length + k;
    return `${line.slice(0, end).replace(/^0+/, '') || '0'}.${line.slice(end)}…`;
  };
  const steps = [[`It's ${moved(0)}`]];
  if (after) steps[0][0] += ` Move the point until the part that repeats comes after it: ${ten(after)} times it is ${moved(after)}`;
  steps.push(
    [`Move it on by ${many(long, 'place')}: ${ten(after + long)} times it is ${moved(after + long)}`],
    [`Subtract, and everything after the point is gone: ${low} times it is ${all}.`, pt.over(all, low)],
    ...pt.shorter(all, low),
  );
  return [pt.treeOf(new Q(all, low)), steps];
}
