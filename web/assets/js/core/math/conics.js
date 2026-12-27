/**
 * Circles, ellipses, parabolas and hyperbolas: what an equation in x and y
 * draws, with the steps. Mirrors src/sparkquill/mathkit/conics.py. An equation
 * of degree 2 has the form Ax^2 + Bxy + Cy^2 + Dx + Ey + F = 0. Without a term
 * in xy, every part is exact. With one, the curve is turned, and the two axes
 * are called u and v. The results are [value, steps, note, table].
 */
import { MathDomainError, MathShapeError, MathUnsolvedError } from '../errors.js';
import { coefficients, simplify } from './algebra.js';
import { HALF, ONE, TWO, ZERO, add, decimal, div, evalf, expand, has, isNum, isZero, letters, mul, neg, num, power, sub, subs, sym, treeOf } from './expr.js';
import * as mx from './matrix.js';
import { toText } from './syntax.js';

const HOW = 'Write an equation in x and y, such as 4x^2 + 9y^2 = 36.';
const HOW_FOCUS = 'Write the focus, the directrix and the eccentricity, as in conic((0, 1), y = -1, 1).';
const NO_LETTERS = 'This needs an equation with x and y, and with numbers for everything else.';
const NO_CONIC = "This isn't an equation of degree 2, so its curve is none of the conic sections.";
const FOUR = num(4);

/** 1, 0 or -1. Exact for fractions, and with a little room for everything else. */
function sign(e) {
  const v = evalf(e);
  return Math.abs(v) < 1e-10 && !isNum(e) ? 0 : Math.sign(v);
}

const say = (e) => toText(treeOf(e));
const pair = (p) => `(${say(p[0])}, ${say(p[1])})`;
const root = (e) => simplify(power(simplify(e), HALF));
/** The number, and about how much it is if it is long to read. */
const exact = (e) => (isNum(e) ? say(e) : `${say(e)} ≈ ${decimal(evalf(e), 5)}`);
const equal = (left, right) => ['rel', '=', left, right];
const square = (name, middle) => ['pow', treeOf(sub(sym(name), middle)), ['num', '2']];
const over = (t, size) => (size.key === '1' ? t : ['div', t, treeOf(size)]);

/** Terms with their signs, the positive ones first. */
function total(terms) {
  const parts = [...terms].sort((p, q) => q[0] - p[0]).map(([s, t]) => (s > 0 ? t : ['neg', t]));
  return parts.length === 1 ? parts[0] : ['add', ...parts];
}

/** The line ax + by = c, solved for one letter. */
function line(a, b, c, names) {
  const [x, y] = names.map(sym);
  const [left, right] = isZero(b) ? [x, div(c, a)] : [y, div(sub(c, mul(a, x)), b)];
  return `${say(left)} = ${say(simplify(expand(right)))}`;
}

const PLACES = { '2,0': 0, '1,1': 1, '0,2': 2, '1,0': 3, '0,1': 4, '0,0': 5 };

/** A, B, C, D, E and F of the equation. */
function sixOf(left, right) {
  const f = simplify(expand(sub(left, right)));
  const names = letters(f);
  if (!names.length || names.some((n) => n !== 'x' && n !== 'y') || has(f, '#i')) throw new MathUnsolvedError(NO_LETTERS, { hint: HOW });
  const out = Array(6).fill(ZERO);
  const inX = coefficients(f, 'x');
  if (!inX) throw new MathUnsolvedError(NO_CONIC, { hint: HOW });
  inX.forEach((part, i) => {
    const inY = coefficients(part, 'y');
    if (!inY) throw new MathUnsolvedError(NO_CONIC, { hint: HOW });
    inY.forEach((c, j) => {
      const place = PLACES[`${i},${j}`];
      if (place === undefined && !isZero(c)) throw new MathUnsolvedError(NO_CONIC, { hint: HOW });
      if (place !== undefined) out[place] = simplify(c);
    });
  });
  if (out.slice(0, 3).every(isZero)) throw new MathUnsolvedError("There are no squares in this equation, so it's a line.", { hint: HOW });
  return out;
}

/** The middle of `first*x^2 + plain*x`, and the step that finds it. */
function completed(first, plain, name) {
  const middle = simplify(div(neg(plain), mul(TWO, first)));
  if (isZero(plain)) return [middle, null];
  const x = sym(name);
  const back = simplify(mul(first, power(middle, TWO)));
  const done = first.key === '1' ? square(name, middle) : ['mul', treeOf(first), square(name, middle)];
  const start = treeOf(expand(add(mul(first, power(x, TWO)), mul(plain, x))));
  return [middle, [`Complete the square for ${name}.`, equal(start, ['add', done, ['neg', treeOf(back)]])]];
}

const nothing = (what, steps) => [['word', 'no points'], steps, what, null];

/** The two lines y = k + s(x - h) and y = k - s(x - h). */
const twoLines = (s, [h, k], names) => [s, neg(s)].map((m) => line(neg(m), ONE, simplify(sub(k, mul(m, h))), names));

/** `p(x - h)^2 + q(y - k)^2 = right` with neither p nor q 0. */
function central(p, q, right, middle, steps, names) {
  const signs = [sign(p), sign(q)];
  const r = sign(right);
  const terms = [p, q].map((c, i) => {
    const t = square(names[i], middle[i]);
    return [signs[i], isNum(c) && c.q.abs().is(1) ? t : ['mul', treeOf(signs[i] > 0 ? c : neg(c)), t]];
  });
  const shown = equal(total(terms), treeOf(right));
  if (JSON.stringify(steps.at(-1)?.[1]) !== JSON.stringify(shown)) steps.push(['Bring the plain numbers to the other side.', shown]);
  if (signs[0] === signs[1] && r !== signs[0]) {
    if (r) return nothing("The left side can't have the sign of the right side, so no point fits.", steps);
    const note = 'Only this one point fits, because two squares add up to 0 only if both are 0.';
    return [['group', '(', ')', ...middle.map(treeOf)], steps, note, null];
  }
  if (!r) {
    steps.push(['The right side is 0, so both squares are equally large, up to the numbers in front. Take the root.', null]);
    return [['word', twoLines(root(neg(div(p, q))), middle, names).join(' or ')], steps, `Two lines that cross at ${pair(middle)}.`, null];
  }
  const sizes = [p, q].map((c) => simplify(div(right, c)));
  if (signs[0] === signs[1] && isZero(simplify(sub(...sizes)))) {
    const value = equal(['add', ...names.map((n, i) => square(n, middle[i]))], treeOf(sizes[0]));
    if (right.key !== sizes[0].key) steps.push([`Divide by ${say(p)}.`, value]);
    const radius = root(sizes[0]);
    // prettier-ignore
    const rows = [['center', pair(middle)], ['radius', exact(radius)], ['eccentricity', '0']];
    return [value, steps, `A circle with the center ${pair(middle)} and the radius ${say(radius)}.`, rows];
  }
  const parts = sizes.map((d, i) => [sign(d), over(square(names[i], middle[i]), sign(d) > 0 ? d : neg(d))]);
  const value = equal(total(parts), ['num', '1']);
  if (right.key !== '1') steps.push([`Divide by ${say(right)}, so that 1 is on the right.`, value]);
  return parted(sizes, signs[0] === signs[1], value, middle, steps, names);
}

/** The parts of an ellipse or a hyperbola in its standard form. */
function parted(sizes, isEllipse, value, middle, steps, names) {
  const isLevel = isEllipse ? evalf(sizes[0]) > evalf(sizes[1]) : sign(sizes[0]) > 0;
  const main = isLevel ? 0 : 1;
  const big = sizes[main];
  const small = isEllipse ? sizes[1 - main] : neg(sizes[1 - main]);
  const [a, b] = [root(big), root(small)];
  const c = root(isEllipse ? sub(big, small) : add(big, small));
  const along = (d, k = main) => middle.map((m, i) => (i === k ? simplify(add(m, d)) : m));
  const both = (d, k = main) => `${pair(along(neg(d), k))} and ${pair(along(d, k))}`;
  const words = isEllipse ? 'The larger number is a^2, and c^2 = a^2 - b^2' : 'a^2 is the number below the positive square, and c^2 = a^2 + b^2';
  const minus = isEllipse ? ['neg', treeOf(small)] : treeOf(small);
  steps.push([`${words} finds the foci.`, equal(['pow', ['sym', 'c'], ['num', '2']], ['add', treeOf(big), minus])]);
  const ends = simplify(div(big, c));
  // prettier-ignore
  const rows = [['center', pair(middle)], ['vertices', both(a)]];
  if (isEllipse) rows.push(['co-vertices', both(b, 1 - main)]);
  rows.push(['foci', both(c)]);
  if (isEllipse) rows.push(['long axis', exact(simplify(mul(TWO, a)))], ['short axis', exact(simplify(mul(TWO, b)))]);
  else rows.push(['asymptotes', twoLines(simplify(isLevel ? div(b, a) : div(a, b)), middle, names).join(' and ')]);
  rows.push(['eccentricity', exact(simplify(div(c, a)))]);
  rows.push(['directrices', [neg(ends), ends].map((d) => `${names[main]} = ${say(along(d)[main])}`).join(' and ')]);
  let where = isLevel ? 'open to the left and to the right' : 'open up and down';
  if (isEllipse) where = isLevel ? 'wider than it is high' : 'higher than it is wide';
  const note = `${isEllipse ? 'An ellipse' : 'A hyperbola'} around ${pair(middle)}${names[0] === 'x' ? `, ${where}` : ''}.`;
  return [value, steps, note, rows];
}

/** `p*x^2 + d*x + e*y + f = 0` for k = 0, and with x and y swapped for k = 1. */
function parabola(p, d, e, f, k, steps, names) {
  const [x, y] = [names[k], names[1 - k]];
  const [middle, step] = completed(p, d, x);
  if (step) steps.push(step);
  const rest = simplify(sub(mul(p, power(middle, TWO)), f));
  if (isZero(e)) {
    const size = simplify(div(rest, p));
    steps.push([`There's no ${y} in it, so ${y} can be anything.`, equal(square(x, middle), treeOf(size))]);
    if (sign(size) < 0) return nothing('A square is never negative, so no point fits.', steps);
    if (!sign(size)) return [['word', `${x} = ${say(middle)}`], steps, 'One line, counted twice.', null];
    const places = [neg(root(size)), root(size)].map((s) => `${x} = ${say(simplify(add(middle, s)))}`);
    return [['word', places.join(' or ')], steps, 'Two parallel lines.', null];
  }
  const fourP = simplify(div(neg(e), p));
  const tip = simplify(div(rest, e));
  const isUp = sign(fourP) > 0;
  const size = isUp ? fourP : neg(fourP);
  const inner = treeOf(sub(sym(y), tip));
  const side = size.key === '1' ? inner : ['mul', treeOf(size), inner];
  const value = equal(square(x, middle), isUp ? side : ['neg', side]);
  steps.push([`Leave the square of ${x} alone on its side.`, value]);
  const p1 = simplify(div(fourP, FOUR));
  steps.push([`The number in front of the bracket is 4p, so p is ${say(p1)}.`, null]);
  const place = (v) => pair(k === 0 ? [middle, v] : [v, middle]);
  let way = `toward ${isUp ? 'larger' : 'smaller'} ${y}`;
  if (names[0] === 'x') way = k === 0 ? (isUp ? 'upward' : 'downward') : isUp ? 'to the right' : 'to the left';
  const rows = [
    ['vertex', place(tip)],
    ['focus', place(simplify(add(tip, p1)))],
    ['directrix', `${y} = ${say(simplify(sub(tip, p1)))}`],
    ['axis', `${x} = ${say(middle)}`],
    ['eccentricity', '1'],
  ];
  return [value, steps, `A parabola with the vertex ${place(tip)}, open ${way}.`, rows];
}

function straight([p, , q, d, e, f], steps, names) {
  if (isZero(q)) return parabola(p, d, e, f, 0, steps, names);
  if (isZero(p)) return parabola(q, e, d, f, 1, steps, names);
  const found = [completed(p, d, names[0]), completed(q, e, names[1])];
  for (const [, step] of found) if (step) steps.push(step);
  const middle = found.map(([m]) => m);
  const right = add(neg(f), mul(p, power(middle[0], TWO)), mul(q, power(middle[1], TWO)));
  return central(p, q, simplify(right), middle, steps, names);
}

const KINDS = { '-1': 'less than 0, as for an ellipse', 0: '0, as for a parabola', 1: 'more than 0, as for a hyperbola' };

/** Turn the axes until the term in xy is gone. */
function turned([a, b, c, d, e, f]) {
  const disc = simplify(sub(power(b, TWO), mul(FOUR, a, c)));
  const long = root(add(power(sub(a, c), TWO), power(b, TWO)));
  const double = simplify(div(sub(a, c), long));
  const cosine = root(div(add(ONE, double), TWO));
  const size = root(div(sub(ONE, double), TWO));
  const sine = sign(b) < 0 ? neg(size) : size;
  const angle = decimal((Math.atan2(evalf(sine), evalf(cosine)) * 180) / Math.PI, 8);
  const now = [
    simplify(div(add(a, c, long), TWO)),
    ZERO,
    simplify(div(sub(add(a, c), long), TWO)),
    simplify(expand(add(mul(d, cosine), mul(e, sine)))),
    simplify(expand(sub(mul(e, cosine), mul(d, sine)))),
    f,
  ].map((v) => (sign(v) ? v : ZERO));
  const [u, v] = ['u', 'v'].map(sym);
  const after = expand(add(mul(now[0], power(u, TWO)), mul(now[2], power(v, TWO)), mul(now[3], u), mul(now[4], v), now[5]));
  const steps = [
    [`B^2 - 4AC = ${say(disc)}. That is ${KINDS[sign(disc)]}.`, null],
    [`Turn the axes by ${angle}°, and the term in xy is gone.`, equal(treeOf(after), ['num', '0'])],
  ];
  const [value, done, note, rows] = straight(now, steps, ['u', 'v']);
  return [
    value,
    done,
    `${note} The u-axis is the x-axis, turned by ${angle}°, and every point below is written as (u, v).`,
    rows && [['turned by', `${angle}°`], ...rows],
  ];
}

/** What the equation draws: its standard form, the steps, what it is, and a table of its parts. */
export function conic(left, right) {
  const six = sixOf(left, right);
  const [value, steps, note, rows] = isZero(six[1]) ? straight(six, [], ['x', 'y']) : turned(six);
  return [value, steps, note, rows && { head: ['part', 'value'], rows }];
}

/** The conic with this focus, directrix and eccentricity. */
export function fromFocus(given, [left, right], ratio) {
  const focus = mx.vector(given);
  if (focus.length !== 2) throw new MathShapeError('The focus needs two coordinates.');
  if (letters(ratio).length || evalf(ratio) <= 0) throw new MathDomainError('The eccentricity must be a number larger than 0.');
  const f = simplify(expand(sub(left, right)));
  const sizes = ['x', 'y'].map((n) => coefficients(f, n)?.slice(1));
  const isLine = !letters(f).some((n) => n !== 'x' && n !== 'y') && sizes.every((s) => s && s.length < 2 && !(s[0] && letters(s[0]).length));
  if (!isLine || !sizes.some((s) => s.length)) throw new MathUnsolvedError('The directrix must be a line, such as y = -1.', { hint: HOW_FOCUS });
  if (isZero(simplify(subs(f, { x: focus[0], y: focus[1] })))) throw new MathDomainError("The focus can't lie on the directrix.");
  const squares = add(...sizes.flat().map((s) => power(s, TWO)));
  const far = expand(add(...['x', 'y'].map((n, i) => power(sub(sym(n), focus[i]), TWO))));
  const near = expand(div(mul(power(ratio, TWO), power(f, TWO)), squares));
  const [value, steps, note, table] = conic(far, near);
  const times = say(ratio) === '1' ? '' : `${say(ratio)} times `;
  const words = `Every point is ${times}as far from the focus as from the directrix. Square both distances.`;
  return [value, [[words, equal(treeOf(far), treeOf(simplify(near)))], ...steps], note, table];
}
