/**
 * Limits with the steps, and what is built from them: values close by, halving,
 * slopes and areas. Mirrors src/sparkquill/mathkit/limits.py. Every function
 * that is exported gives back [value, steps, note, table].
 */
import { MathDomainError, MathError, MathLimitError, MathUnsolvedError } from '../errors.js';
// prettier-ignore
import { NEG_INF, asFraction, cancelSteps, coefficients, factor, onlyThese, pickLetter, polyOf, simplify, together } from './algebra.js';
import * as ca from './calculus.js';
// prettier-ignore
import { HALF, INF, MINUS, ONE, ZERO, add, compileReal, decimal, div, evalf, expand, has, isInt, isNum, isZero, letters, mul, num, power,
  sameValue, sub, subs, sym, treeOf, walk } from './expr.js';
import { Q } from './rational.js';
import { closedSum } from './series.js';
import { toText } from './syntax.js';

const SHOWN = 7; // figures of a decimal in a table
const MAX_HALVES = 40;
const MAX_BARS = 1000;
const MAX_ROWS = 12;

const say = (e) => toText(treeOf(e));
const over = (top, low) => ['div', top, treeOf(low)];
const isEndless = (e) => has(e, '#inf');
const attempt = (make, ...classes) => {
  try {
    return make();
  } catch (err) {
    onlyThese(err, ...classes);
    return null;
  }
};
const valueAt = (e, x, at) => attempt(() => simplify(subs(e, { [x]: at })), MathDomainError, MathLimitError);
const numberAt = (run, x, v) => attempt(() => decimal(run({ [x]: v }), SHOWN), MathDomainError) ?? 'undefined';

// --- limits -----------------------------------------------------------------

function goesTo(e) {
  if (e.key === INF.key) return 'grows without end';
  return e.key === NEG_INF.key ? 'falls without end' : `goes to ${say(e)}`;
}

/** The limit, and how to get there by hand. */
export function limit(e, x, at, side = 0) {
  let out;
  try {
    out = ca.limit(e, x, at, side);
  } catch (err) {
    if (side || !(err instanceof MathDomainError) || err.message !== ca.APART) throw err;
    const ends = [-1, 1].map((s) => attempt(() => ca.limit(e, x, at, s), MathError));
    if (ends.includes(null)) throw err;
    const [left, right] = ends.map(goesTo);
    throw new MathDomainError(`There is no limit: from the left it ${left}, and from the right it ${right}.`);
  }
  if (!has(e, x) || letters(at).length) return [out, [], '', null];
  if (letters(e).length > 1) {
    const short = isZero(at) ? without(...asFraction(together(e)), x) : null;
    const steps = short && [
      [`Cancel the ${x}.`, treeOf(short)],
      [`Let ${x} go to 0.`, treeOf(out)],
    ];
    return [out, steps ?? [], '', null];
  }
  const steps = isEndless(at) ? farOut(e, x, at, out) : closeBy(e, x, at, out);
  return [out, steps.length ? steps : onTheWay(e, x, at, side), '', null];
}

/** The steps for a fraction of polynomials far out. */
function farOut(e, x, at, out) {
  const [a, b] = asFraction(together(e)).map((p) => polyOf(p, x));
  if (!a || !b) return [];
  if (b.length === 1) {
    return [['Far out, only the highest power counts.', treeOf(mul(num(a.at(-1).div(b[0])), power(sym(x), num(a.length - 1))))]];
  }
  const n = b.length - 1;
  const parts = [a, b].map((p) =>
    fractionSum(
      p.map((c, i) => [c, i - n]),
      x,
    ),
  );
  const first = [`Divide everything above and below by ${say(power(sym(x), num(n)))}, the highest power below.`, ['div', ...parts]];
  if (isEndless(out)) return [first, [`The bottom goes to ${say(num(b.at(-1)))}, and the top doesn't stop.`, null]];
  const left = ['div', treeOf(num(a.length > n ? a[n] : 0)), treeOf(num(b.at(-1)))];
  return [first, [`A number divided by a power of ${x} goes to 0. This is left:`, left]];
}

/** `3 + 2/x - 1/x^2`, the highest power first. */
function fractionSum(terms, x) {
  const out = [];
  for (const [c, p] of terms.reverse()) {
    if (!c.sign) continue;
    const size = treeOf(p <= 0 ? num(c.abs()) : mul(num(c.abs()), power(sym(x), num(p))));
    const part = p >= 0 ? size : over(size, power(sym(x), num(-p)));
    out.push(c.sign < 0 ? ['neg', part] : part);
  }
  return out.length === 1 ? out[0] : ['add', ...out];
}

const holdsFractions = (k) => k.kind === '+' && k.args.some((t) => letters(asFraction(t)[1]).length);

/** The steps for a limit at a number. */
function closeBy(e, x, at, out) {
  const here = valueAt(e, x, at);
  if (here && !isEndless(here) && sameValue(here, out)) return [[`The graph has no gap at ${x} = ${say(at)}, so put the number in.`, treeOf(out)]];
  let [top, low] = asFraction(e);
  const steps = [];
  if ([...walk(e)].some(holdsFractions)) {
    const one = together(e);
    [top, low] = asFraction(one);
    steps.push(['Write it as one fraction, and cancel what is the same.', treeOf(one)]);
  }
  const [above, below] = [top, low].map((p) => valueAt(p, x, at));
  if (!above || !below) return [];
  if (!isZero(below)) return steps.length && sameValue(div(above, below), out) ? [...steps, [`Now put in ${x} = ${say(at)}.`, treeOf(out)]] : [];
  if (!isZero(above)) return [...steps, ...grows(x, at, out)];
  steps.push([`Put in ${x} = ${say(at)}, and it says 0/0. That can be anything, so the fraction has to change first.`, null]);
  let short = null;
  if (polyOf(top, x) && polyOf(low, x)) {
    if (cancelSteps(div(top, low))[0].length) {
      short = simplify(div(top, low));
      steps.push(['Factor above and below.', over(treeOf(factor(top)), factor(low))]);
      steps.push([`Cancel what is the same. Only ${x} = ${say(at)} gets lost, and a limit doesn't look there.`, treeOf(short)]);
    }
  } else {
    const made = ca.rationalized(div(top, low));
    if (made && made.slice(1).some((p) => polyOf(expand(p), x))) {
      steps.push([`Multiply above and below by ${say(made[0])}, so that the root disappears.`, over(treeOf(made[1]), made[2])]);
      short = simplify(div(made[1], made[2]));
      if (valueAt(short, x, at)) steps.push(['Cancel what is the same.', treeOf(short)]);
    }
  }
  if (!short) return [];
  const end = valueAt(short, x, at);
  if (!end) return isEndless(out) ? [...steps, ...grows(x, at, out)] : [];
  return sameValue(end, out) ? [...steps, [`Now put in ${x} = ${say(at)}.`, treeOf(end)]] : [];
}

function grows(x, at, out) {
  const sign = out.key === INF.key ? 'above' : 'below';
  return [[`At ${x} = ${say(at)}, the bottom is 0 and the top isn't, so the values grow without end. Close by, they are ${sign} 0.`, null]];
}

/** Places on the way to `at`, from each side that counts. */
function places(at, side) {
  if (!Number.isFinite(at)) return [1, 2, 3, 4].map((k) => Math.sign(at) * 10 ** k);
  const [left, right] = [-1, 1].map((s) => [1, 2, 3].map((k) => at + s * new Q(1, 10 ** k).toNumber()));
  if (side) return side < 0 ? left : right;
  return [...left, ...right.reverse()];
}

function onTheWay(e, x, at, side) {
  const run = compileReal(e);
  const seen = places(evalf(at), side || 1)
    .map((v) => [v, numberAt(run, x, v)])
    .filter(([, y]) => y !== 'undefined');
  return seen.length ? [[`Values on the way there: ${seen.map(([v, y]) => `${y} at ${x} = ${decimal(v)}`).join('; ')}.`, null]] : [];
}

/** A table of the values close to a place, or far out. */
export function near(e, at) {
  const x = pickLetter(e);
  const [run, there] = [compileReal(e), evalf(at)];
  const rows = places(there, 0).map((v) => [decimal(v), numberAt(run, x, v)]);
  if (Number.isFinite(there)) {
    const here = valueAt(e, x, at);
    rows.splice(3, 0, [decimal(there), here ? decimal(evalf(here), SHOWN) : 'undefined']);
  }
  let out = e;
  let note = '';
  try {
    [out] = limit(e, x, at);
  } catch (err) {
    onlyThese(err, MathDomainError, MathUnsolvedError);
    if (err instanceof MathDomainError) [out, note] = [['word', 'none'], err.message];
  }
  return [out, [], note, { head: [x, say(e)], rows }];
}

// --- a zero between two places ----------------------------------------------

/** Halve the stretch where the sign changes, again and again. */
export function bisect(e, low, high, times) {
  const x = pickLetter(e);
  if (!isNum(low) || !isNum(high)) throw new MathDomainError('The two places have to be numbers.', { hint: 'An example: bisect(x^2 - 2, 1, 2).' });
  let [a, b] = [low.q, high.q].sort((p, q) => p.cmp(q));
  if (times < 1 || times > MAX_HALVES) throw new MathLimitError(`The stretch can be halved from 1 to ${MAX_HALVES} times.`);
  const run = compileReal(e);
  const at = (q) => run({ [x]: q.toNumber() });
  const [start, end] = [at(a), at(b)];
  if (start === 0 || end === 0) {
    const zero = num(start === 0 ? a : b);
    return [zero, [], `It is 0 at ${x} = ${say(zero)} already.`, null];
  }
  if (start > 0 === end > 0) {
    throw new MathDomainError('The values at both ends have the same sign, so there may be no zero between them.', {
      hint: 'Choose two places where one value is below 0 and the other one above.',
    });
  }
  const table = { head: ['from', 'to', 'middle', 'value there'], rows: [] };
  const half = (p, q) => p.add(q).div(new Q(2));
  const shown = (q) => decimal(q.toNumber());
  for (let i = 0; i < times; i += 1) {
    const middle = half(a, b);
    const y = at(middle);
    table.rows.push([...[a, b, middle].map(shown), decimal(y, SHOWN)]);
    if (y === 0) return [num(middle), [], `It is exactly 0 at ${x} = ${say(num(middle))}.`, table];
    [a, b] = y > 0 === start > 0 ? [middle, b] : [a, middle];
  }
  return [half(a, b).toNumber(), [], `If the graph has no gap, a zero is between ${shown(a)} and ${shown(b)}.`, table];
}

// --- a slope from two places ------------------------------------------------

/** A fraction of polynomials in `h` without the powers of `h` that both have. */
function without(top, low, h) {
  const both = [top, low].map((p) => coefficients(p, h));
  if (both.includes(null)) return null;
  const starts = both.map((cs) => cs.findIndex((c) => !isZero(c))).map((i, j) => (i < 0 ? both[j].length : i));
  const first = Math.min(...starts);
  return div(...both.map((cs) => add(...cs.slice(first).map((c, i) => mul(c, power(sym(h), num(i)))))));
}

/** The slope between two places that are `h` apart, and what it becomes as `h` goes to 0. */
export function differenceQuotient(e, at = null) {
  const x = pickLetter(e);
  const h = [...'hkdmn'].find((c) => !letters(e).includes(c));
  const place = at ?? sym(x);
  if (letters(place).some((c) => c !== x)) throw new MathDomainError('The place has to be a number.');
  const out = attempt(() => simplify(subs(ca.diff(e, x), { [x]: place })), MathDomainError);
  if (!out) {
    const hint = 'Perhaps the graph has a gap or a corner there, or it goes straight up.';
    throw new MathDomainError(`There is no slope at ${x} = ${say(place)}.`, { hint });
  }
  const further = expand(subs(e, { [x]: add(place, sym(h)) }));
  const gap = simplify(expand(sub(further, simplify(subs(e, { [x]: place })))));
  const steps = [
    [`Go ${h} further:`, treeOf(further)],
    [`Subtract the value at ${say(place)}, and divide by ${h}:`, over(treeOf(gap), sym(h))],
  ];
  if (isZero(gap)) return [out, [steps[0], ["The value doesn't change, so the slope is 0.", null]], '', null];
  const [top, low] = asFraction(together(div(gap, sym(h))));
  let short = without(top, low, h);
  let why = `Cancel the ${h}.`;
  if (!short) {
    const made = ca.rationalized(div(top, low));
    if (made) {
      steps.push([`Multiply above and below by ${say(made[0])}, so that the roots disappear above.`, over(treeOf(simplify(made[1])), made[2])]);
      short = simplify(div(made[1], made[2]));
    }
  } else if (letters(asFraction(gap)[1]).length) why = `Write it as one fraction, and cancel the ${h}.`;
  const end = short && valueAt(short, h, ZERO);
  if (!end || !sameValue(end, out)) {
    return [out, steps, `Here the ${h} can't be canceled with algebra alone. The result comes from the rules of calculus.`, null];
  }
  return [out, [...steps, [why, treeOf(short)], [`Let ${h} go to 0.`, treeOf(out)]], '', null];
}

// --- an area from rectangles ------------------------------------------------

/** Where in its strip a rectangle takes its height, for the sides -1, 0 and 1. */
const ENDS = [
  ['left end', ZERO],
  ['middle', HALF],
  ['right end', ONE],
];

/** The area under a curve with `n` rectangles of the same width, each as high as the curve at its left end, middle or right end. */
export function rectangles(e, a, b, n, side = 1) {
  const x = letters(e).length ? pickLetter(e) : 'x';
  if (letters(a).length || letters(b).length || evalf(a) >= evalf(b)) {
    throw new MathDomainError('The area needs two numbers, the smaller one first.', { hint: 'An example: rectangles(x^2, 0, 3, 6).' });
  }
  const [where, shift] = ENDS[side + 1];
  const width = simplify(div(sub(b, a), n));
  if (letters(n).length) return anyNumber(e, x, a, n, width, shift, where);
  if (!isInt(n) || n.q.sign <= 0 || n.q.toNumber() > MAX_BARS) {
    throw new MathLimitError(`There can be from 1 to ${MAX_BARS} rectangles, or a letter such as n for any number of them.`);
  }
  const count = n.q.toNumber();
  const spots = Array.from({ length: count }, (_, k) => simplify(add(a, mul(add(num(k), shift), width))));
  const run = compileReal(e);
  const real = spots.map((p) => run({ [x]: evalf(p) })); // a height that isn't real raises an error
  let heights = null;
  let out;
  if (coefficients(e, x) || count <= MAX_ROWS) {
    heights = spots.map((p) => simplify(subs(e, { [x]: p })));
    out = simplify(mul(width, add(...heights)));
  } else {
    const [total, size] = [(y) => y, Math.abs].map((f) => real.reduce((sum, y) => sum + f(y), 0));
    out = Math.abs(total) > 1e-12 * size ? evalf(width) * total : 0;
  }
  const from = evalf(a) >= 0 ? say(a) : `(${say(a)})`;
  const steps = [
    [`Each rectangle is this wide: (${say(b)} - ${from})/${count}`, treeOf(width)],
    [`Take each height at the ${where}, add the heights, and multiply by the width.`, typeof out === 'number' ? null : treeOf(out)],
  ];
  const table = count <= MAX_ROWS ? { head: [x, 'height'], rows: spots.map((p, i) => [say(p), say(heights[i])]) } : null;
  return [out, steps, '', table];
}

function anyNumber(e, x, a, n, width, shift, where) {
  const k = [...'kjm'].find((c) => !letters(n).includes(c) && c !== x);
  if (!coefficients(e, x) || n.kind !== 's' || n.name === x || letters(e).some((c) => c !== x)) {
    throw new MathUnsolvedError('A formula for any number of rectangles needs a polynomial.', { hint: 'An example: rectangles(x^2, 0, 3, n).' });
  }
  const place = expand(add(a, mul(add(sym(k), MINUS, shift), width)));
  const term = expand(mul(subs(e, { [x]: place }), width));
  const [out] = closedSum(term, k, 1, n);
  const steps = [
    ['Each rectangle is this wide:', treeOf(width)],
    [`The ${where} of rectangle number ${k}:`, treeOf(place)],
    [`The height there times the width is the area of rectangle number ${k}:`, treeOf(term)],
    [`Add them up for ${k} from 1 to ${say(n)}.`, treeOf(out)],
  ];
  return [out, steps, `As ${say(n)} grows without end, this goes to ${say(ca.limit(out, n.name, INF))}, the exact area.`, null];
}
