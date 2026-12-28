/**
 * Fractions step by step: shorten them, compare them, and calculate with them
 * as you would on paper. Mirrors src/sparkquill/mathkit/parts.py. The functions
 * for the tools give back [value, steps, note, table]. Fractions are Q, and
 * their tops and bottoms BigInt.
 */
import { MathDomainError, MathLimitError, MathSyntaxError } from '../errors.js';
import { compare as compareWholes } from './columns.js';
import { is } from './data.js';
import { Q, absBig, gcdBig } from './rational.js';
import { times, w } from './wholes.js';

const MAX_DIGITS = 15;
const MAX_FRACTIONS = 8;
const MAX_STEPS = 60;
const LIMIT = 10n ** BigInt(MAX_DIGITS);

const minusOf = (t) => ['neg', t];
/** A fraction as it's written, not shortened. */
export function over(a, b) {
  if (b === 1n) return w(a);
  return a < 0n ? minusOf(over(-a, b)) : ['div', w(a), w(b)];
}
export const treeOf = (v) => over(v.n, v.d);
const lcm = (a, b) => (a / gcdBig(a, b)) * b;
const small = (...ns) => ns.every((n) => absBig(n) < LIMIT);
const plural = (n) => (n === 1n ? '' : 's');

/** 7/4 as 1 3/4. */
export function asMixed(v) {
  const a = absBig(v.n);
  const [whole, top] = [a / v.d, a % v.d];
  let t = ['mixed', String(whole), String(top), String(v.d)];
  if (!top) t = w(whole);
  else if (!whole) t = over(top, v.d);
  return v.n < 0n ? minusOf(t) : t;
}

const isPlain = (t) => t[0] === 'num' && /^\d+$/.test(t[1]);

/** The top and the bottom of a number that is written as a whole number, a fraction or a mixed number. */
export function read(t) {
  if (t[0] === 'neg') {
    const found = read(t[1]);
    return found && [-found[0], found[1]];
  }
  if (isPlain(t)) return [BigInt(t[1]), 1n];
  if (t[0] === 'mixed') {
    const [whole, top, low] = t.slice(1).map(BigInt);
    return low ? [whole * low + top, low] : null;
  }
  if (t[0] === 'div' && isPlain(t[1]) && isPlain(t[2]) && BigInt(t[2][1])) return [BigInt(t[1][1]), BigInt(t[2][1])];
  return null;
}
const isValue = (t) => read(t) !== null;

const tooLong = () => new MathLimitError(`This works for numbers with up to ${MAX_DIGITS} digits.`);

function limited(...vs) {
  if (vs.length > MAX_FRACTIONS) throw new MathLimitError(`At most ${MAX_FRACTIONS} fractions at a time.`);
  if (!small(...vs.flatMap((v) => [v.n, v.d]))) throw tooLong();
}

/** How a fraction gets as short as possible, in one go. */
export function shorter(a, b) {
  const g = gcdBig(a, b);
  return g === 1n ? [] : [[`Shorten: divide the top and the bottom by ${g}.`, is(over(a, b), over(a / g, b / g))]];
}

// --- one fraction -----------------------------------------------------------

/** A fraction, as short as possible, one prime after the other. */
export function shorten(t) {
  const found = read(t);
  if (!found) throw new MathSyntaxError('This needs a fraction, such as 84/126.');
  let [a, b] = found;
  if (!small(a, b)) throw tooLong();
  const all = gcdBig(a, b);
  const steps = [];
  for (let [g, p] = [all, 2n]; g > 1n;) {
    if (g % p) p = p * p <= g ? p + 1n : g;
    else {
      steps.push([`Both can be divided by ${p}.`, is(over(a, b), over(a / p, b / p))]);
      [a, b, g] = [a / p, b / p, g / p];
    }
  }
  const note = steps.length > 1 ? `You can do it in one go: ${all} is the largest number that divides both.` : '';
  if (!steps.length) steps.push([`No number above 1 divides both ${a} and ${b}, so it can't get shorter.`]);
  return [over(a, b), steps, note];
}

/** A fraction as whole ones and a part. */
export function mixed(v) {
  limited(v);
  const [a, b] = [absBig(v.n), v.d];
  const [whole, top] = [a / b, a % b];
  if (b === 1n) return [asMixed(v), [["It's a whole number already."]]];
  if (!whole) return [asMixed(v), [[`${a} is less than ${b}, so there isn't a single whole one in it.`]]];
  const goes = `How often does ${b} go into ${a}? ${whole} time${plural(whole)}, and ${top} ${top === 1n ? 'is' : 'are'} left.`;
  const steps = [
    [goes, is(w(a), ['add', times(w(whole), w(b)), w(top)])],
    [`So it's ${whole} whole one${plural(whole)}, and ${top} of ${b} parts.`, is(over(a, b), ['mixed', String(whole), String(top), String(b)])],
  ];
  return [asMixed(v), steps];
}

// --- several fractions ------------------------------------------------------

const different = (vs) => vs.filter((v, i) => vs.findIndex((x) => x.eq(v)) === i);

/** The tops and the bottom of some fractions with one bottom, and how to get there. */
function toSame(vs) {
  const low = vs.map((v) => v.d).reduce(lcm);
  if (!small(low)) throw tooLong();
  const names = [...new Set(vs.map((v) => v.d))];
  const steps = [];
  if (names.length > 1) steps.push([`The smallest number that ${names.slice(0, -1).join(', ')} and ${names.at(-1)} divide is ${low}.`]);
  different(vs).forEach((v) => {
    const k = low / v.d;
    if (k > 1n) steps.push([`Multiply the top and the bottom of ${v} by ${k}.`, is(treeOf(v), over(v.n * k, low))]);
  });
  return [vs.map((v) => v.n * (low / v.d)), low, steps];
}

/** Fractions, all cut into pieces of the same size. */
export function commonBottom(...vs) {
  limited(...vs);
  const [tops, low, steps] = toSame(vs);
  if (!steps.length) steps.push(['They have the same bottom already.']);
  return [['group', '[', ']', ...tops.map((a) => over(a, low))], steps];
}

/** Which of two numbers is larger. */
export function compare(a, b) {
  if (a.d === 1n && b.d === 1n && a.n >= 0n && b.n >= 0n) return compareWholes(a.n, b.n);
  limited(a, b);
  const gap = a.cmp(b);
  const sign = ['<', '=', '>'][gap + 1];
  const value = ['rel', sign, treeOf(a), treeOf(b)];
  if (!gap) return [value, [['Shortened, they are the same.']]];
  if (a.n === b.n && a.n > 0n) {
    const [more, less] = gap > 0 ? [a, b] : [b, a];
    return [value, [[`The tops are the same. Pieces get smaller when there are more of them, so ${more} is larger than ${less}.`]]];
  }
  const [[p, q], low, steps] = toSame([a, b]);
  if (low === 1n) return [value, [[`${p < q ? p : q} is further to the left on the number line.`]]];
  steps.push(['Now the pieces have the same size, so compare the tops.', ['rel', sign, over(p, low), over(q, low)]]);
  return [value, steps];
}

/** A part of a number, such as 3/4 of 60. */
export function partOf(share, whole) {
  limited(share, whole);
  if (share.sign < 0 || whole.sign < 0) throw new MathDomainError('This works with numbers from 0 up.');
  const { n: a, d: b } = share;
  const [one, out] = [whole.div(new Q(b)), share.mul(whole)];
  const steps = b > 1n ? [[`Divide by ${b}. That's one part of ${b}.`, is(['div', treeOf(whole), w(b)], treeOf(one))]] : [];
  if (a !== 1n || !steps.length) {
    steps.push([b > 1n ? `Take ${a} of these parts.` : `Take it ${a} time${plural(a)}.`, is(['mul', w(a), treeOf(one)], treeOf(out))]);
  }
  return [treeOf(out), steps];
}

/** The whole number behind a part: 3/4 of what is 45? */
export function wholeFrom(share, part) {
  limited(share, part);
  if (share.sign <= 0 || part.sign < 0) throw new MathDomainError('This needs a share above 0 and a part from 0 up.');
  const { n: a, d: b } = share;
  const [one, out] = [part.div(new Q(a)), part.div(share)];
  const steps = [a > 1n ? [`${part} is ${a} parts. Divide by ${a} to get one part.`, is(['div', treeOf(part), w(a)], treeOf(one))] : [`${part} is one part.`]];
  if (b > 1n) steps.push([`The whole has ${b} of these parts.`, is(['mul', w(b), treeOf(one)], treeOf(out))]);
  return [treeOf(out), steps];
}

// --- calculating ------------------------------------------------------------

/** 1/2*3/4 is typed as (1/2*3)/4. Here it's 1/2 times 3/4 again. */
function tidy(t) {
  if (!Array.isArray(t)) return t;
  const [kind, up, low] = t.map(tidy);
  if (kind === 'div' && up[0] === 'mul' && isPlain(low) && isPlain(up.at(-1)) && BigInt(low[1])) {
    if (up.slice(1, -1).some((x) => x[0] === 'div' || x[0] === 'mixed')) return [...up.slice(0, -1), ['div', up.at(-1), low]];
  }
  return t.map(tidy);
}

function joinSums(kind, [p, q], [r, s]) {
  const put = (x, y) => ['add', x, kind === 'add' ? y : minusOf(y)];
  const steps = [];
  let low = q;
  if (q !== s) {
    low = lcm(q, s);
    const before = put(over(p, q), over(r, s));
    [p, r] = [p * (low / q), r * (low / s)];
    if (!small(low, p, r)) return null;
    const how = q > 1n && s > 1n ? `Write both with the bottom ${low}.` : `Write the whole number with the bottom ${low}, too.`;
    steps.push([how, is(before, put(over(p, low), over(r, low)))]);
  }
  const out = kind === 'add' ? p + r : p - r;
  const word = kind === 'add' ? 'Add' : 'Subtract';
  steps.push([low > 1n ? `${word} the tops. The bottom stays.` : `${word}.`, is(put(over(p, low), over(r, low)), over(out, low))]);
  return [new Q(out, low), [...steps, ...shorter(out, low)]];
}

function joinProduct([p, q], [r, s]) {
  const [top, low] = [p * r, q * s];
  if (!small(top, low)) return null;
  let how = 'Multiply the tops, and multiply the bottoms.';
  if (q === 1n && s === 1n) how = 'Multiply.';
  else if (q === 1n || s === 1n) how = 'Multiply the top. The bottom stays.';
  return [new Q(top, low), [[how, is(['mul', over(p, q), over(r, s)], over(top, low))], ...shorter(top, low)]];
}

function joinQuotient([p, q], [r, s]) {
  if (!r) throw new MathDomainError("You can't divide by zero.");
  const before = ['div', over(p, q), over(r, s)];
  if (q === 1n && s === 1n) {
    const out = new Q(p, r);
    return [out, [['Divide.', is(before, treeOf(out))]]];
  }
  const by = new Q(r, s);
  const turned = r < 0n ? [-s, -r] : [s, r];
  const done = joinProduct([p, q], turned);
  if (!done) return null;
  const how = `Dividing by ${by} is the same as multiplying by ${new Q(1n).div(by)}.`;
  return [done[0], [[how, is(before, ['mul', over(p, q), over(...turned)])], ...done[1]]];
}

function joinPower([p, q], [k, one], exponent) {
  if (one !== 1n || k < 1n || k * BigInt(Math.max(...[p, q].map((n) => String(absBig(n)).length))) > BigInt(MAX_DIGITS)) return null;
  const [top, low] = [p ** k, q ** k];
  const how = q === 1n ? 'Take the power.' : 'Take the power of the top and of the bottom.';
  return [new Q(top, low), [[how, is(['pow', over(p, q), exponent], over(top, low))], ...shorter(top, low)]];
}

/** 1 3/4 as 7/4. */
function opened(t) {
  const [whole, top, low] = t.slice(1).map(BigInt);
  const all = whole * low + top;
  return [`Write ${whole} ${top}/${low} as a fraction: ${whole} * ${low} + ${top} = ${all} parts of 1/${low}.`, is(t, over(all, low))];
}

/** The first operation in a tree, from the left: the tree after it, and its steps. Null if that isn't possible. */
function next(t) {
  const [kind, ...parts] = t;
  if (kind === 'neg') {
    const found = isValue(parts[0]) ? null : next(parts[0]);
    return found && [minusOf(found[0]), found[1]];
  }
  if (!['add', 'mul', 'div', 'pow'].includes(kind)) return null;
  const minus = parts.map((x) => kind === 'add' && x[0] === 'neg');
  const shown = parts.map((x, i) => (minus[i] ? x[1] : x));
  const open = shown.findIndex((x) => !isValue(x));
  if (open >= 0) {
    const found = next(shown[open]);
    return found && [[kind, ...parts.map((x, i) => (i !== open ? x : minus[i] ? minusOf(found[0]) : found[0]))], found[1]];
  }
  const steps = shown
    .slice(0, 2)
    .filter((x) => x[0] === 'mixed')
    .map(opened);
  let one = read(shown[0]);
  const two = read(shown[1]);
  if (minus[0]) one = [-one[0], one[1]];
  let done;
  if (kind === 'add') done = joinSums(minus[1] ? 'sub' : 'add', one, two);
  else if (kind === 'mul') done = joinProduct(one, two);
  else if (kind === 'div') done = joinQuotient(one, two);
  else done = joinPower(one, two, parts[1]);
  if (!done) return null;
  const value = treeOf(done[0]);
  return [parts.length === 2 ? value : [kind, value, ...parts.slice(2)], [...steps, ...done[1]]];
}

export function sayMixed(v) {
  const a = absBig(v.n);
  return `${v.n < 0n ? '-' : ''}${a / v.d} ${a % v.d}/${v.d}`;
}

/** The steps of a calculation with fractions, and the result as a mixed number. Null if there's nothing to do. */
export function inParts(start) {
  let t = tidy(start);
  const alone = read(t);
  if (alone) {
    if (!small(...alone) || alone[1] === 1n) return null;
    const inside = t[0] === 'neg' ? t[1] : t;
    const steps = [...(inside[0] === 'mixed' ? [opened(inside)] : []), ...shorter(...alone)];
    return steps.length ? [steps, ''] : null;
  }
  const steps = [];
  const hasMinus = t[0] === 'neg';
  while (!isValue(t)) {
    const found = steps.length < MAX_STEPS ? next(t) : null;
    if (!found) return null;
    [t] = found;
    steps.push(...found[1]);
    if (!isValue(t)) steps.push(['Now it says:', t]);
  }
  const [top, low] = read(t);
  const v = new Q(top, low);
  if (hasMinus) steps.push(...shorter(-top, low), ['The minus in front changes the sign.', treeOf(v)]);
  else steps.push(...shorter(top, low));
  return [steps, v.d > 1n && absBig(v.n) > v.d ? `As a mixed number, that's ${sayMixed(v)}.` : ''];
}
