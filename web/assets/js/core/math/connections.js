/**
 * Two lists that belong together: how they move, the line that fits best, what
 * it misses, curves that fit, and how sure a forecast is. Mirrors
 * src/sparkquill/mathkit/connections.py. Every function that is exported gives
 * back [value, steps, note, table]. The first list is always x, and the second
 * one y.
 */
import { MathDomainError, MathLimitError, MathShapeError } from '../errors.js';
import { simplify } from './algebra.js';
import { less } from './chance.js';
import { average, digits, is, listOf, short, treeFor } from './data.js';
import { needNumbers } from './distributions.js';
import { HALF, TWO, add, decimal, div, evalf, isZero, mul, num, power, sub } from './expr.js';
import { degrees, tEnd } from './hypotheses.js';
import * as nt from './numbers.js';
import { bothWays, ends, figure, inside, reach, root, rounded, share, sideBySide, squared, sureness } from './samples.js';
import { toText } from './syntax.js';

const MAX_PAIRS = 200;
/** A longer list gets no table. */
const MAX_ROWS = 30;

const { abs, exp, log, max, min, sqrt } = Math;
const total = (list) => list.reduce((sum, v) => sum + v, 0);
const sumOf = (us, vs) => simplify(add(...us.map((u, i) => mul(u, vs[i]))));

/** Both means, and the sums of squares and products around them. */
class Pairs {
  constructor(xs, ys, { least = 2, arePlaces = false } = {}) {
    if (xs.length < least) throw new MathShapeError(`This needs at least ${least === 2 ? 'two' : 'three'} pairs.`);
    if (xs.length > MAX_PAIRS) throw new MathLimitError(`At most ${MAX_PAIRS} pairs fit here.`);
    Object.assign(this, { xs, ys, n: xs.length, places: arePlaces });
    [this.a, this.b] = [xs, ys].map(average);
    this.dx = xs.map((v) => simplify(sub(v, this.a)));
    this.dy = ys.map((v) => simplify(sub(v, this.b)));
    this.xx = sumOf(this.dx, this.dx);
    this.xy = sumOf(this.dx, this.dy);
    this.yy = sumOf(this.dy, this.dy);
  }

  means() {
    return ['The means of both lists.', sideBySide(treeFor(this.a), treeFor(this.b))];
  }

  products() {
    const which = this.places ? 'the places of x and y' : 'x and y';
    return [`For each pair, multiply how far ${which} are from their means. Add all of these.`, treeFor(this.xy)];
  }

  squares(letter) {
    const which = this.places ? `place of ${letter}` : letter;
    return [`Square how far each ${which} is from its mean. Add all of these.`, treeFor(letter === 'x' ? this.xx : this.yy)];
  }

  line() {
    if (isZero(this.xx)) throw new MathDomainError('All the x values are the same, so no line fits.');
    const slope = simplify(div(this.xy, this.xx));
    return [slope, simplify(sub(this.b, mul(slope, this.a)))];
  }

  /** How far each pair is from the means, and both distances multiplied. */
  table() {
    const { xs, ys, dx, dy } = this;
    return tableOf(
      ['x', 'y', 'x - mean', 'y - mean', 'product'],
      xs.map((x, i) => [x, ys[i], dx[i], dy[i], simplify(mul(dx[i], dy[i]))]),
    );
  }
}

const tableOf = (head, rows) => (rows.length > MAX_ROWS ? undefined : { head, rows: rows.map((row) => row.map(short)) });
const at = (slope, start, x) => simplify(add(mul(slope, x), start));
const isDigits = (tree, text) => tree[0] === 'num' && tree[1] === text;

/** `1.5x - 2` with rounded numbers. */
function lineTree(slope, start, x = ['sym', 'x']) {
  const size = figure(abs(slope));
  let first = isDigits(size, '1') && x[0] !== 'num' ? x : ['mul', size, x];
  if (slope < 0) first = ['neg', first];
  if (isDigits(figure(start), '0')) return first;
  return start > 0 ? ['add', first, figure(start)] : less(first, figure(-start));
}

/** The note for a line that has fractions in it. */
function roundedLine(slope, start) {
  const sizes = [slope, start].map(evalf);
  if (sizes.every((v) => decimal(v, 5) === decimal(v, 15))) return '';
  return `As decimals, that's about y = ${toText(lineTree(...sizes))}.`;
}

function direction(size) {
  if (isZero(size)) return "There's no line in it, neither up nor down. There may still be a curve.";
  return evalf(size) > 0 ? 'Above 0: where x is large, y tends to be large, too.' : 'Below 0: where x is large, y tends to be small.';
}

/** The covariance: do both lists grow together? */
export function together(xs, ys) {
  const p = new Pairs(xs, ys);
  const out = simplify(div(p.xy, num(p.n - 1)));
  const last = [`Divide by one less than the ${p.n} pairs.`, is(['div', treeFor(p.xy), digits(p.n - 1)], treeFor(out))];
  return [out, [p.means(), p.products(), last], direction(p.xy), p.table()];
}

function mustChange(p) {
  if (isZero(p.xx) || isZero(p.yy)) throw new MathDomainError('One list never changes, so there is no correlation.');
}

/** The correlation, and the step that finds it. */
function strength(p) {
  const r = simplify(div(p.xy, power(mul(p.xx, p.yy), HALF)));
  const tree = ['div', treeFor(p.xy), root(['mul', treeFor(p.xx), treeFor(p.yy)])];
  return [r, ['Divide by the root of both sums of squares, multiplied.', rounded(tree, evalf(r))]];
}

/** How closely both lists follow a line, from -1 to 1. */
export function correlation(xs, ys) {
  const p = new Pairs(xs, ys);
  mustChange(p);
  const [r, last] = strength(p);
  return [r, [p.means(), p.products(), p.squares('x'), p.squares('y'), last], direction(p.xy), p.table()];
}

/** What is left of the squares in y around the best line. */
const leftOver = (p) => simplify(sub(p.yy, div(power(p.xy, TWO), p.xx)));

/** The share of the spread in y that the line explains. */
export function explained(xs, ys) {
  const p = new Pairs(xs, ys);
  mustChange(p);
  const out = simplify(div(power(p.xy, TWO), mul(p.xx, p.yy)));
  const left = treeFor(leftOver(p));
  const steps = [
    p.squares('y'),
    ['Do the same with the gaps between each y and the line.', left],
    ["What's the share that is gone?", is(less(digits(1), ['div', left, treeFor(p.yy)]), treeFor(out))],
  ];
  return [out, steps, 'This is also the square of the correlation.'];
}

function gapsOf(p, slope, start) {
  const on = p.xs.map((x) => at(slope, start, x));
  const gaps = p.ys.map((y, i) => simplify(sub(y, on[i])));
  return [
    gaps,
    tableOf(
      ['x', 'y', 'on the line', 'gap'],
      p.xs.map((x, i) => [x, p.ys[i], on[i], gaps[i]]),
    ),
  ];
}

/** A number in a product: brackets around a negative one. */
const factor = (v) => (evalf(v) < 0 ? inside(treeFor(v)) : treeFor(v));

/** The line with the smallest sum of squared gaps. The value is its slope and its height at 0. */
export function bestLine(xs, ys) {
  const p = new Pairs(xs, ys);
  const [slope, start] = p.line();
  const back = less(treeFor(p.b), ['mul', factor(slope), factor(p.a)]);
  const steps = [
    p.means(),
    p.products(),
    p.squares('x'),
    ["Divide the first sum by the second one. That's the slope.", is(['div', treeFor(p.xy), treeFor(p.xx)], treeFor(slope))],
    ['The line goes through the point of both means. Go back from there to x = 0.', is(back, treeFor(start))],
  ];
  return [[slope, start], steps, roundedLine(slope, start), gapsOf(p, slope, start)[1]];
}

const lineStep = (slope, start) => [
  'The line that fits best.',
  ['rel', roundedLine(slope, start) ? '≈' : '=', ['sym', 'y'], lineTree(evalf(slope), evalf(start))],
];

/** How far each y is above the line that fits best. */
export function residuals(xs, ys) {
  const p = new Pairs(xs, ys);
  const line = p.line();
  const [gaps, table] = gapsOf(p, ...line);
  const steps = [lineStep(...line), ['For each pair, take y, less the height of the line there.', listOf(gaps)]];
  return [gaps, steps, "They always add up to 0. Look for a pattern in them: if there is one, a line isn't the right shape.", table];
}

function outside(p, x) {
  const sizes = p.xs.map(evalf);
  if (min(...sizes) <= evalf(x) && evalf(x) <= max(...sizes)) return '';
  return "That's outside your data, so nobody knows if the line still holds there.";
}

/** The height of the best line at x. */
export function predict(xs, ys, x) {
  needNumbers(x);
  const p = new Pairs(xs, ys);
  const [slope, start] = p.line();
  const out = at(slope, start, x);
  const last = ['Put in the value for x.', rounded(lineTree(evalf(slope), evalf(start), factor(x)), evalf(out))];
  return [out, [lineStep(slope, start), last], outside(p, x)];
}

// --- ranks -------------------------------------------------------------------

/** 1 for the smallest value, and so on. Equal values share their places. */
function ranks(vs) {
  const sizes = vs.map(evalf);
  return sizes.map((a) => num(2 * sizes.filter((b) => b < a - 1e-12).length + sizes.filter((b) => abs(b - a) <= 1e-12).length + 1, 2));
}

/** The correlation of the places, and not of the values: does y always go up when x does? */
export function byRank(xs, ys) {
  void new Pairs(xs, ys);
  const [first, second] = [xs, ys].map(ranks);
  const p = new Pairs(first, second, { arePlaces: true });
  mustChange(p);
  const [r, last] = strength(p);
  const table = tableOf(
    ['x', 'y', 'place of x', 'place of y'],
    xs.map((x, i) => [x, ys[i], first[i], second[i]]),
  );
  const steps = [
    ['Give each x its place, from the smallest to the largest. Equal ones share their places.', listOf(first)],
    ['Do the same for y.', listOf(second)],
    p.products(),
    p.squares('x'),
    p.squares('y'),
    last,
  ];
  return [r, steps, direction(p.xy), table];
}

// --- could it be luck? -------------------------------------------------------

/** The line, and the usual size of a gap. */
function noise(xs, ys) {
  const p = new Pairs(xs, ys, { least: 3 });
  const [slope, start] = p.line();
  const left = evalf(leftOver(p));
  if (left <= 1e-12 * max(1, evalf(p.yy))) throw new MathDomainError('All the points are exactly on a line, so there are no gaps to go by.');
  const size = sqrt(left / (p.n - 2));
  const words = 'The usual size of a gap: add the squares of all the gaps, divide by two less than the number of pairs, and take the root.';
  return { p, slope, start, size, steps: [lineStep(slope, start), [words, rounded(root(['div', figure(left), digits(p.n - 2)]), size)]] };
}

function slopeError(p, size) {
  const error = size / sqrt(evalf(p.xx));
  const tree = ['div', figure(size), root(figure(evalf(p.xx)))];
  return [error, ['The standard error of the slope: divide by the root of the squares in x.', rounded(tree, error)]];
}

/** Could this slope be luck, if x and y have nothing to do with each other? */
export function slopeTest(xs, ys) {
  const { p, slope, size, steps } = noise(xs, ys);
  const [error, second] = slopeError(p, size);
  const t = evalf(slope) / error;
  const far = ['How many standard errors is the slope away from 0?', rounded(['div', figure(evalf(slope)), figure(error)], t)];
  return tEnd(t, p.n - 2, [...steps, second, far]);
}

function tFar(level, df) {
  const t = nt.tInverse((1 + level) / 2, df);
  return [t, [`The middle ${share(level)} of the t curve with ${degrees(df)} go this many standard errors to each side.`, figure(t)]];
}

/** Where the true slope is, with this level. */
export function slopeInterval(xs, ys, level) {
  const sure = sureness(level);
  const { p, slope, size, steps } = noise(xs, ys);
  const [error, second] = slopeError(p, size);
  const [t, third] = tFar(sure, p.n - 2);
  const m = evalf(slope);
  const [low, high] = [m - t * error, m + t * error];
  const isIn = low <= 0 && high >= 0;
  const note = isIn ? '0 is inside, so there may be no connection at all.' : '0 is outside, so luck alone hardly explains the slope.';
  return [ends(low, high), [...steps, second, third, reach(t, error), bothWays(figure(m), m, t * error)], note];
}

/** Where one new y will be at this x, and where the mean of all of them is. */
export function forecast(xs, ys, x, level) {
  needNumbers(x);
  const sure = sureness(level);
  const { p, slope, start, size, steps } = noise(xs, ys);
  const away = evalf(x) - evalf(p.a);
  const part = 1 / p.n + (away * away) / evalf(p.xx);
  const middle = evalf(at(slope, start, x));
  const [meanError, error] = [size * sqrt(part), size * sqrt(1 + part)];
  const [t, third] = tFar(sure, p.n - 2);
  const far = ['div', squared(away >= 0 ? figure(away) : inside(figure(away))), figure(evalf(p.xx))];
  const row = (words, e) => [words, decimal(middle - t * e, 5), decimal(middle + t * e, 5)];
  const words = "A new value has a gap of its own, and the line isn't sure either. It's less sure the further you go from the mean of x.";
  const all = [
    ...steps,
    ['The height of the line there.', rounded(lineTree(evalf(slope), evalf(start), factor(x)), middle)],
    [words, rounded(['mul', figure(size), root(['add', digits(1), ['div', digits(1), digits(p.n)], far])], error)],
    third,
    reach(t, error),
    bothWays(figure(middle), middle, t * error),
  ];
  const table = { head: ['Interval for', 'from', 'to'], rows: [row('one new value', error), row('the mean there', meanError)] };
  return [ends(middle - t * error, middle + t * error), all, outside(p, x), table];
}

// --- curves ------------------------------------------------------------------

function logs(vs, letter) {
  const sizes = vs.map(evalf);
  if (min(...sizes) <= 0) throw new MathDomainError(`Every ${letter} must be above 0, because this takes its logarithm.`);
  return sizes.map(log);
}

function fit(xs, ys) {
  const [a, b] = [total(xs) / xs.length, total(ys) / ys.length];
  const wide = total(xs.map((x) => (x - a) ** 2));
  if (wide <= 1e-12 * max(1, a * a)) throw new MathDomainError('All the x values are the same, so no curve fits.');
  const slope = total(xs.map((x, i) => (x - a) * (ys[i] - b))) / wide;
  return [slope, b - slope * a];
}

const inList = (vs) => ['group', '[', ']', ...vs.map(figure)];
const ln = (letter) => ['call', 'ln', ['sym', letter]];
const powerOfE = (v, out) => rounded(['pow', ['const', 'e'], figure(v)], out);
const isCurve = (...factors) => ['rel', '=', ['sym', 'y'], ['mul', ...factors]];

/** The curve y = a·b^x: a straight line for the logarithms of y. */
export function growth(xs, ys) {
  void new Pairs(xs, ys);
  const heights = logs(ys, 'y');
  const [slope, start] = fit(xs.map(evalf), heights);
  const [a, b] = [exp(start), exp(slope)];
  const note = `With each step of 1 in x, y ${b >= 1 ? 'grows' : 'shrinks'} by about ${decimal(abs(100 * (b - 1)), 4)}%.`;
  const steps = [
    ['Take the logarithm of each y.', inList(heights)],
    ['The line that fits best for these logarithms.', ['rel', '≈', ln('y'), lineTree(slope, start)]],
    ['Undo the logarithm.', sideBySide(powerOfE(start, a), powerOfE(slope, b))],
  ];
  return [isCurve(figure(a), ['pow', figure(b), ['sym', 'x']]), steps, note];
}

/** The curve y = a·x^b: a straight line for the logarithms of both. */
export function powerLaw(xs, ys) {
  void new Pairs(xs, ys);
  const [first, second] = [logs(xs, 'x'), logs(ys, 'y')];
  const [slope, start] = fit(first, second);
  const a = exp(start);
  const steps = [
    ['Take the logarithm of each x, and of each y.', sideBySide(inList(first), inList(second))],
    ['The line that fits best for these logarithms.', ['rel', '≈', ln('y'), lineTree(slope, start, ln('x'))]],
    ['Undo the logarithm. The slope becomes the exponent.', powerOfE(start, a)],
  ];
  return [isCurve(figure(a), ['pow', ['sym', 'x'], figure(slope)]), steps, `Twice the x gives about ${decimal(2 ** slope, 4)} times the y.`];
}
