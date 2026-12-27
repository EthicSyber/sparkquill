/**
 * Derivatives with the steps somebody would take by hand, rule by rule, and
 * slopes of curves that aren't functions. Mirrors
 * src/sparkquill/mathkit/derivatives.py. Every function that is exported gives
 * back [value, steps, note, table], and the two lines give [sides, steps]. The
 * value always comes from `diff` in calculus.js; the steps only tell the way.
 */
import { MathDomainError, MathLimitError, MathUnsolvedError } from '../errors.js';
import { asFraction, equation, pickLetter, simplify, splitLogs } from './algebra.js';
import { diff } from './calculus.js';
// prettier-ignore
import { E, MINUS, ONE, ZERO, add, content, div, expand, fn, has, isInt, isNum, isZero, letters, mul, neg, num, power, sameValue, splitCoef,
  sub, subs, sym, treeOf, writtenTerms } from './expr.js';
import { sortBy } from './rational.js';
import { toText } from './syntax.js';

const MAX_STEPS = 40;
const SLOPE = "y'";
const NAMES = 'uvpqrsmnkjgwcd'; // for the parts of a function, two for each level

const say = (e) => toText(treeOf(e));
const slopeOf = (e, x) => simplify(diff(e, x));
const said = (words) => [words, null];

/** A product as it stands, without the factors that are 1. */
export function times(...trees) {
  const left = trees.filter((t) => !(t[0] === 'num' && t[1] === '1'));
  if (!left.length) return ['num', '1'];
  return left.length === 1 ? left[0] : ['mul', ...left];
}

const summed = (trees) => (trees.length === 1 ? trees[0] : ['add', ...trees]);
const factorsOf = (e) => (e.kind === '*' ? e.args : [e]);

/** A sum of powers written with exponents only: `x^(1/2) + 3x^(-2)`. */
export function powerTree(e) {
  const out = writtenTerms(e).map((t) => {
    const [c, rest] = splitCoef(t);
    const size = treeOf(num(c.sign < 0 ? c.neg() : c));
    const [base, p] = rest.kind === '^' ? rest.args : [rest, ONE];
    const body = rest.key === '1' ? size : times(size, p.key === '1' ? treeOf(base) : ['pow', treeOf(base), treeOf(p)]);
    return c.sign < 0 ? ['neg', body] : body;
  });
  return summed(out);
}

/** A number, or a number times a power of `x`. */
export function isPower(e, x) {
  const [, rest] = splitCoef(e);
  if (!has(rest, x)) return true;
  const fs = factorsOf(rest).filter((f) => has(f, x));
  return fs.length === 1 && (fs[0].kind === 's' || (fs[0].kind === '^' && fs[0].args[0].kind === 's' && isNum(fs[0].args[1])));
}

export const hasEasyExponents = (e, x) =>
  writtenTerms(e)
    .flatMap(factorsOf)
    .every((f) => !(f.kind === '^' && f.args[0].key === x) || (isInt(f.args[1]) && f.args[1].q.sign > 0));

/** The steps for terms that are all powers. */
function powers(e, x) {
  const out = slopeOf(e, x);
  if (!has(e, x)) return [[`${say(e)} doesn't change, so its derivative is 0.`, treeOf(ZERO)]];
  if (e.kind !== '+' && (e.kind === 's' || (!has(out, x) && splitCoef(e)[1].kind === 's'))) {
    return [[`${say(e)} has the same slope everywhere.`, treeOf(out)]];
  }
  const first = hasEasyExponents(e, x) ? [] : [['Write it with exponents.', powerTree(e)]];
  const words = 'The exponent comes to the front, and then it gets 1 smaller.';
  return [...first, [e.kind === '+' ? `Go term by term. ${words}` : words, treeOf(out)]];
}

/** The outer function with `u` for what is inside, and the inside. */
function outerOf(e, u, x) {
  if (e.kind === 'f' && e.args.length === 1) return [fn(e.name, u), e.args[0]];
  if (e.kind === 'f' && e.name === 'log') return [fn('log', u, e.args[1]), e.args[0]];
  if (e.kind !== '^') return null;
  const [base, p] = e.args;
  return !has(base, x) ? [power(base, u), p] : [power(u, p), base];
}

/** The steps for one part, and the line with its derivative. */
function part(name, e, x, names) {
  const steps = explain(e, x, names);
  return [steps.slice(0, -1), said(`${name} = ${say(e)}, so ${name}' = ${say(slopeOf(e, x))}.`)];
}

/** The steps for the derivative of `e`. The last one has the result, perhaps not in its shortest form. */
function explain(e, x, names) {
  if (writtenTerms(e).every((t) => isPower(t, x))) return powers(e, x);
  if (e.kind === '+') return sum(e, x, names);
  const c = mul(...factorsOf(e).filter((f) => !has(f, x)));
  const rest = mul(...factorsOf(e).filter((f) => has(f, x)));
  if (c.key !== '1') {
    return [...explain(rest, x, names), [`The factor ${say(c)} in front stays.`, times(treeOf(c), treeOf(slopeOf(rest, x)))]];
  }
  const [top, low] = asFraction(rest);
  if (has(low, x) && has(top, x)) return quotient(top, low, x, names);
  if (rest.kind === '*') {
    const [first, ...others] = inOrder(rest);
    return product(first, mul(...others), x, names);
  }
  return chain(rest, x, names);
}

/** The factors as they are written: powers first, then functions. */
const inOrder = (e) => sortBy(e.args, (f) => [f.kind === 'f', f.kind === '^' && letters(f.args[1]).length > 0, f.key.length, f.key]);

function sum(e, x, names) {
  const terms = writtenTerms(e);
  const plain = terms.filter((t) => isPower(t, x));
  const steps = [];
  if (plain.length) {
    const easy = add(...plain);
    steps.push(said(`Go term by term. ${say(easy)} becomes ${say(slopeOf(easy, x))}.`));
  }
  for (const t of terms) if (!isPower(t, x)) steps.push(...explain(t, x, names));
  return [...steps, ['Put the terms together.', treeOf(add(...terms.map((t) => slopeOf(t, x))))]];
}

function product(u, v, x, names) {
  const [a, b] = names;
  const [before, one] = part(a, u, x, names.slice(2));
  const [between, two] = part(b, v, x, names.slice(2));
  const rule = summed([times(treeOf(slopeOf(u, x)), treeOf(v)), times(treeOf(u), treeOf(slopeOf(v, x)))]);
  const words = `This is a product ${a}*${b}. Product rule: ${a}'*${b} + ${a}*${b}'.`;
  return [said(words), ...before, one, ...between, two, ['Put them into the rule.', rule]];
}

function quotient(u, v, x, names) {
  const [a, b] = names;
  const [before, one] = part(a, u, x, names.slice(2));
  const [between, two] = part(b, v, x, names.slice(2));
  const top = ['add', times(treeOf(slopeOf(u, x)), treeOf(v)), ['neg', times(treeOf(u), treeOf(slopeOf(v, x)))]];
  const words = `This is a fraction ${a}/${b}. Quotient rule: (${a}'*${b} - ${a}*${b}')/${b}^2.`;
  return [said(words), ...before, one, ...between, two, ['Put them into the rule.', ['div', top, ['pow', treeOf(v), ['num', '2']]]]];
}

function chain(e, x, names) {
  if (e.kind === '^' && has(e.args[0], x) && has(e.args[1], x)) return bothPlaces(e, x);
  const [name] = names;
  const found = outerOf(e, sym(name), x);
  if (!found) return [['The rule for this function gives:', treeOf(slopeOf(e, x))]];
  const [outer, inside] = found;
  const slope = simplify(diff(outer, name));
  if (inside.key === x) return [[known(e, x), treeOf(slopeOf(e, x))]];
  const [before, one] = part(name, inside, x, names.slice(2));
  const after = subs(slope, { [name]: inside });
  return [
    said(`This is a function inside a function: ${say(outer)} with ${name} = ${say(inside)}.`),
    ...before,
    one,
    [`The derivative of ${say(outer)} is ${say(slope)}. Chain rule: multiply it by ${name}'.`, times(treeOf(after), treeOf(slopeOf(inside, x)))],
  ];
}

const known = (e, x) =>
  e.kind === '^' && e.args[0].key === E.key ? `${say(e)} is its own derivative.` : `The derivative of ${say(e)} is ${say(slopeOf(e, x))}.`;

/** The letter is in the base and in the exponent. */
function bothPlaces(e, x) {
  const log = mul(e.args[1], fn('ln', e.args[0]));
  const slope = slopeOf(log, x);
  return [
    said(`${x} is in the base and in the exponent, so take the logarithm of both sides: ln(y) = ${say(log)}.`),
    said(`The derivative of the left side is y'/y, and the one of the right side is ${say(slope)}.`),
    ['Multiply by y.', times(treeOf(e), treeOf(slope))],
  ];
}

/** Ends the steps with the value, if they don't already. */
export function finish(steps, out) {
  const last = steps.at(-1)?.[1];
  return last && toText(last) === say(out) ? steps : [...steps, ['Tidy up.', treeOf(out)]];
}

/** How many functions, powers and products are inside each other at most. */
function levels(e) {
  if (!'+*^f'.includes(e.kind)) return 0;
  return Math.max(0, ...e.args.map(levels)) + (e.kind === '*' ? e.args.length - 1 : 1);
}

/** The derivative, or the derivative of the derivative and so on, with every step. */
export function derivative(e, x, count = 1) {
  if (count < 1 || count > 20) throw new MathLimitError('From 1 to 20 derivatives can be taken at once.');
  if (count === 1) {
    const out = slopeOf(e, x);
    const names = [...NAMES].filter((n) => !has(e, n));
    const steps = levels(e) * 2 > names.length ? [] : finish(explain(e, x, names), out);
    return [out, steps.length <= MAX_STEPS ? steps : [], '', null];
  }
  const steps = [];
  for (let k = 1; k <= count; k += 1) {
    e = slopeOf(e, x);
    steps.push([`Derivative number ${k}:`, treeOf(e)]);
  }
  return [e, steps, '', null];
}

// --- through the logarithm --------------------------------------------------

/** The derivative of a product, a quotient or a power by way of `ln y`. */
export function throughTheLog(e) {
  const x = pickLetter(e);
  if (!'*^'.includes(e.kind) || !has(e, x)) {
    throw new MathUnsolvedError('This works for a product, a quotient or a power.', { hint: 'An example: logdiff(x^x).' });
  }
  const [log, how] = splitLogs(fn('ln', e));
  const side = slopeOf(log, x);
  const out = slopeOf(e, x);
  const left = treeOf(fn('ln', sym('y')));
  const steps = [
    ['Take the logarithm of both sides.', equation(fn('ln', sym('y')), fn('ln', e))],
    ...how.map(([words, t]) => [words, ['rel', '=', left, t]]),
    ["Take the derivative of both sides. On the left, the chain rule gives y'/y.", ['rel', '=', ['div', ['sym', SLOPE], ['sym', 'y']], treeOf(side)]],
    ['Multiply by y.', times(treeOf(e), treeOf(side))],
  ];
  return [out, finish(steps, out), '', null];
}

// --- curves that aren't functions -------------------------------------------

/** `left = right` as `f = 0`: the derivatives of f with respect to x and to y. */
function slopes(left, right) {
  const f = sub(left, right);
  if (!has(f, 'x') || !has(f, 'y')) {
    throw new MathUnsolvedError('This needs an equation with x and y.', { hint: 'An example: implicit(x^2 + y^2 = 25).' });
  }
  const [dx, dy] = [slopeOf(f, 'x'), slopeOf(f, 'y')];
  if (isZero(dy)) throw new MathDomainError('This equation has no y left, so there is no slope to find.');
  return [dx, dy];
}

/** The derivative of one side with respect to x, with y' where y has changed. */
function sideTree(e) {
  const [dx, dy] = [slopeOf(e, 'x'), slopeOf(e, 'y')];
  const parts = [];
  if (!isZero(dx)) parts.push(treeOf(dx));
  if (!isZero(dy)) parts.push(times(treeOf(dy), ['sym', SLOPE]));
  const flat = parts.flatMap((p) => (p[0] === 'add' ? p.slice(1) : [p]));
  return flat.length ? summed(flat) : ['num', '0'];
}

const spotOf = (at) => `(${say(at[0])}, ${say(at[1])})`;

/** The slope of a curve given by an equation with x and y, everywhere or at one of its points. */
export function implicit(left, right, at = null) {
  const [dx, dy] = slopes(left, right);
  const whole = content(expand(add(dx, mul(dy, sym(SLOPE)))));
  const shared = num(whole.d, whole.n);
  const out = simplify(neg(div(expand(mul(dx, shared)), expand(mul(dy, shared)))));
  const steps = [
    ["Take the derivative of both sides. y depends on x, so the chain rule gives a factor y' for every y.", ['rel', '=', sideTree(left), sideTree(right)]],
    ["Solve for y'.", ['rel', '=', ['sym', SLOPE], treeOf(out)]],
  ];
  if (!at) return [out, steps, "This is the slope y' at a point (x, y) of the curve.", null];
  const m = slopeAt(left, right, at);
  if (!m) throw new MathDomainError(`The curve goes straight up at ${spotOf(at)}, so there is no slope.`);
  return [m, [...steps, [`Put in the point ${spotOf(at)}.`, treeOf(m)]], '', null];
}

/** The slope at a point, or null if the curve goes straight up there. */
function slopeAt(left, right, at) {
  const here = { x: at[0], y: at[1] };
  if (letters(add(...at)).length) throw new MathDomainError('The point needs two numbers.');
  const [dx, dy] = slopes(left, right);
  if (!sameValue(subs(left, here), subs(right, here))) throw new MathDomainError(`The point ${spotOf(at)} isn't on this curve.`);
  const [a, b] = [dx, dy].map((d) => simplify(subs(d, here)));
  if (!isZero(b)) return simplify(neg(div(a, b)));
  if (isZero(a)) throw new MathDomainError(`The curve has no single direction at ${spotOf(at)}. It may cross itself or have a tip there.`);
  return null;
}

/** The tangent, or with `across` the normal, at a point of a curve with x and y: its two sides, and the steps. */
export function curveLine(left, right, at, across = false) {
  const m = slopeAt(left, right, at);
  return through(m, at, across, [said(m ? `The slope at ${spotOf(at)} is ${say(m)}.` : 'The tangent goes straight up there.')]);
}

/** The tangent or the normal of `y = e` at one place. */
export function graphLine(e, at, across = false) {
  const x = pickLetter(e);
  const [m, y] = [diff(e, x), e].map((f) => simplify(subs(f, { [x]: at })));
  const steps = [said(`The slope there is ${m}.`), said(`The point is (${at}, ${y}).`)];
  return through(m, [at, y], across, steps, x);
}

function through(m, [x, y], across, steps, letter = 'x') {
  if (across) {
    steps = [...steps, said('The normal is perpendicular to the tangent, so turn the slope upside down and change its sign.')];
    if (!m) m = ZERO;
    else m = isZero(m) ? null : simplify(div(MINUS, m));
  }
  if (!m) return [[sym(letter), x], steps];
  return [[sym('y'), simplify(expand(add(mul(m, sub(sym(letter), x)), y)))], steps];
}
